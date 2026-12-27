"""A first-in, first-out lease on a shared local resource.

A stack with a `running` probe has one holder, the head of its queue, and only once the stack is
down. A stack with `slots` is a counted pool: the first `slots` names hold it. A name queued for
every slot holds it alone, and nothing behind it is granted until it releases. The queue is one
file per clone URL on this machine, so every worktree and clone of a repo reads the same one.
"""

import fcntl
import hashlib
import os
import re
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from .common import Refusal, common_dir, git, shell, tail


def _repo_key(url):
    """`host/owner/repo` for any form of a remote URL; a local path stays a path."""
    url = url.rstrip("/").removesuffix(".git")
    remote = (re.fullmatch(r"[a-z+]+://(?:[^@/]*@)?([^/:]+)(?::\d+)?/(.*)", url)
              or re.fullmatch(r"(?:[^@/]*@)?([^/:]{2,}):(.*)", url))
    if not remote:
        return url
    return f"{remote[1]}/{remote[2].strip('/')}".lower()


# A queue line is a name, followed by this when the name wants every slot of a pool.
ALL = "\tall"


def _name(entry):
    return entry.removesuffix(ALL)


def _place(queue, who):
    return next((place for place, entry in enumerate(queue) if _name(entry) == who), None)


class Lease:
    def __init__(self, cwd, name, stack, shell_prefix):
        self.cwd, self.name, self.stack, self.shell_prefix = cwd, name, stack, shell_prefix
        self.shown_probe_error = None
        self.slots = stack.get("slots")
        origin = git(cwd, "remote", "get-url", "origin", check=False)
        key = _repo_key(origin.stdout.strip()) if origin.returncode == 0 else str(common_dir(cwd))
        label = key.rsplit("/", 1)[-1]
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
        self.dir = (state / "spec-factory" / "stack" /
                    f"{label}-{hashlib.sha256(key.encode()).hexdigest()[:8]}")
        self.dir.mkdir(parents=True, exist_ok=True)
        self.queue_file = self.dir / f"{name}.queue"

    def queue(self):
        return self.queue_file.read_text().splitlines() if self.queue_file.exists() else []

    @contextmanager
    def locked(self):
        """Every change to the queue runs under one lock, so two joins cannot interleave."""
        with open(self.dir / f"{self.name}.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            queue = self.queue()
            yield queue
            temp = self.queue_file.with_suffix(".tmp")
            temp.write_text("".join(f"{waiter}\n" for waiter in queue))
            temp.replace(self.queue_file)

    def log(self, text):
        with open(self.dir / f"{self.name}.log", "a") as out:
            out.write(f"{datetime.now():%F %T} {text}\n")

    def running(self):
        """What is up, or None when that cannot be told. Unknown is never read as down."""
        try:
            done = shell(self.stack["running"], self.shell_prefix, self.cwd, capture_output=True,
                         text=True)
        except Refusal as refusal:
            self._show_probe_error(str(refusal))
            return None
        if done.returncode != 0:
            # The prefix program can start and then refuse, and only its own message says why.
            if self.shell_prefix and done.stderr.strip():
                self._show_probe_error(tail(done.stderr, 3))
            return None
        return [line for line in done.stdout.splitlines() if line.strip()]

    def _show_probe_error(self, text):
        """`wait` probes every few seconds, so a reason is shown only when it changes."""
        if text != self.shown_probe_error:
            self.shown_probe_error = text
            print(text, file=sys.stderr, flush=True)

    def holds(self, queue, who):
        place = _place(queue, who)
        if place is None:
            return False
        if self.slots is None:
            return place == 0
        if queue[place].endswith(ALL):
            return place == 0
        return place < self.slots and not any(entry.endswith(ALL) for entry in queue[:place])

    def join(self, who, every=False):
        if every and self.slots is None:
            raise Refusal(2, f"--all takes every slot of a counted pool, and {self.name} has none")
        with self.locked() as queue:
            place = _place(queue, who)
            if place is None:
                queue.append(who + ALL if every else who)
                self.log(f"join {who}" + (" all" if every else ""))
                return len(queue)
            if every and not queue[place].endswith(ALL):
                raise Refusal(1, f"{who} already has one place in the {self.name} queue: release "
                                 "it before asking for every slot")
            return place + 1

    def wait(self, who, every=False):
        self.join(who, every)
        poll = float(os.environ.get("FACTORY_STACK_POLL_SECONDS", "10"))
        warned = False
        while True:
            queue = self.queue()
            if _place(queue, who) is None:
                raise Refusal(1, f"{who} was dropped from the {self.name} queue: not granted")
            if self.holds(queue, who):
                if self.slots is not None:
                    self.log(f"grant {who}")
                    print(f"granted: {who} holds the {self.name} pool")
                    return
                running = self.running()
                if running is None and not warned:
                    print(f"cannot tell whether the {self.name} stack is up, still waiting",
                          file=sys.stderr, flush=True)
                    warned = True
                elif running == []:
                    self.log(f"grant {who}")
                    print(f"granted: {who} holds the {self.name} stack")
                    return
            time.sleep(poll)

    def release(self, who):
        if self.slots is not None:
            with self.locked() as queue:
                if not self.holds(queue, who):
                    raise Refusal(1, f"{who} holds no slot of the {self.name} pool")
                queue.pop(_place(queue, who))
                self.log(f"release {who}")
                print(f"released a slot of the {self.name} pool")
            return
        running = self.running()
        if running is None:
            raise Refusal(1, f"refusing: cannot tell whether the {self.name} stack is down")
        if running:
            raise Refusal(1, f"refusing: the {self.name} stack is still up; {self.stack['down']} "
                             f"first:\n" + "\n".join(running))
        with self.locked() as queue:
            if not queue or queue[0] != who:
                raise Refusal(1, f"{who} does not hold the {self.name} lease; the holder is "
                                 f"'{queue[0] if queue else ''}'")
            queue.pop(0)
            self.log(f"release {who}")
            print(f"released; the next holder is '{queue[0] if queue else ''}'")

    def drop(self, who):
        with self.locked() as queue:
            queue[:] = [entry for entry in queue if _name(entry) != who]
            self.log(f"drop {who}")

    def status(self):
        if self.slots is not None:
            queue = self.queue()
            print(f"{self.name} pool, {self.slots} slots:")
            for place, entry in enumerate(queue, 1):
                who = _name(entry)
                print(f"{place}. {who}" + (" (every slot)" if entry.endswith(ALL) else "") +
                      (" holds" if self.holds(queue, who) else " waits"))
            return
        print(f"{self.name} queue (the first name holds the lease):")
        for place, who in enumerate(self.queue(), 1):
            print(f"{place}. {who}")
        running = self.running()
        print(f"{self.name} stack:")
        if running is None:
            raise Refusal(1, "  (cannot tell what is running)")
        for line in running:
            print(f"  {line}")
