# Spec factory

The words for running a repository's issues through supervised Claude Code sessions.

## Language

**Spec**:
An issue whose sub-issues are all tickets. It lands as one pull request.
_Avoid_: epic, parent issue

**Umbrella**:
An issue that groups specs. Nothing runs it.

**Ticket**:
An issue one worker can finish.

**Loose ticket**:
A ticket that belongs to no spec.

**Lane**:
A chain of specs that must land one after another, each blocked by the one before.

**Coordinator**:
The session that runs one spec or ticket set and writes no code.

**Worker**:
A session that builds, reviews or fixes, in its own worktree.

**Drain**:
The session that starts coordinators for approved work until none is left.
_Avoid_: orchestrator, scheduler

**Parked**:
Waiting on a person's answer, while other work goes on.
_Avoid_: blocked (which means an open blocked-by edge or a session at a prompt)
