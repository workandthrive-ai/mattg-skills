---
name: drain
description: Work through a repo's approved backlog unattended, one coordinator per spec.
disable-model-invocation: true
---

Start a coordinator for each approved spec and watch them until nothing approved is left. You pick
work and watch: coordinators run the specs, and their workers write the code.

Read [`rules.md`](../implement-spec-run/rules.md) and
[`unattended.md`](../implement-spec-run/unattended.md) first. Load the `herdr-orchestrate` skill and
pass its *Detect* check. Run in the main checkout, in auto mode, on Sonnet: stop and say which of
these is missing.

GitHub is the only tracker. Readiness is its labels, and order is its native blocked-by edges.

## 1. Start

Read `[drain]` from `.claude/factory.toml` on `origin/<default>`: `coordinators` (3), `serial`
(none) and `usage_limit` (85).

Your state is `<git-common-dir>/factory/drain.json`: for each coordinator and fix worker its name,
address, spec, PR, stacked base and the last review comment handled. Write it after every launch
and every result. When it exists, reconcile it with `hc ls --json` and GitHub: wait on the live
ones, and for one that has fallen back to a shell, `hc kill`, `hc rm` and launch it again. It
resumes its own branch.

Usage comes from `${XDG_STATE_HOME:-~/.local/state}/spec-factory/usage.json`, which the user's
statusline writes (the README has the lines). When it is missing, say that usage is unchecked and
go on.

## 2. Survey

`git fetch origin`, then read every open issue with its labels, author, assignees, parent,
sub-issues and open blockers (`gh api graphql --paginate`).

| Kind | What it is | Run by |
|---|---|---|
| Spec | An issue whose sub-issues are all tickets | `implement-spec-run` |
| Umbrella | An issue with a sub-issue that has its own sub-issues | Nothing: take the specs and tickets under it |
| Loose ticket | An issue with no sub-issues whose parent is not a spec | `orchestrate-tickets`, up to 5 together |

Eligible work passes *What to take* in `unattended.md`, is unassigned, has no open blocker and no
open PR, and no running coordinator holds it. A spec is eligible when at least one of its tickets
is. A spec with an open drain PR is eligible again when a ticket of it regains `ready-for-agent`.
An approved spec with no sub-issues (`to-spec` writes a "Problem Statement" heading) is reported as
needing `/to-tickets`.

**Serial files.** Where two specs that are ready or running would both change files under `serial`,
and no blocked-by path joins them, add the edge yourself with `gh issue edit <later> --add-blocked-by
<earlier>`, and report it.

**Stacking.** A spec whose one open blocker is a spec with an open PR from this drain, where that PR
is not itself stacked, is eligible with `base=<that PR's branch>`. One deep.

## 3. Tend the open PRs

For each PR this drain opened, send one fix worker when it needs one:

| State | Do |
|---|---|
| A check failed for a reason unrelated to the diff | `gh run rerun <run> --failed`, once. A second failure: file an issue labelled `needs-triage` |
| A check failed because of the diff | Fix it |
| It conflicts with its base | Merge the base and resolve |
| A new review comment from someone with write access | Address it, and reply |
| It is stacked and the PR under it has merged | Merge `origin/<default>`, then `gh pr edit <N> --base <default>` and `gh pr ready <N>` |

A fix worker is `factory-launch pr-<N>-fix --branch <head> --base <head>` on the sensitive tier with
`--permission-mode auto`. Fill [`brief.md`](../implement-spec-run/brief.md) with its fix-worker
blocks, and have it run the gate and push. Merging into the default branch stays the human's.

## 4. Launch

A slot is free while fewer than `coordinators` coordinators are live. A blocked one counts. Start
nothing new while `seven_day.used_percentage` in the usage file is at or past `usage_limit` and its
`resets_at` is ahead, or while `factory-stack status` shows a name waiting for every slot.

Fill free slots with specs before loose tickets, taking first what the most open issues depend on,
then the oldest. For each, write a short brief naming the repo and the spec or tickets, then:

```sh
factory-launch coord-<N> --in-place --model sonnet --effort medium --permission-mode auto \
  --brief <file> --prompt "/spec-factory:implement-spec-run #<N> unattended [base=<branch>]"
```

For loose tickets, name it `coord-t<first N>` and use
`/spec-factory:orchestrate-tickets #<N> #<M> unattended`. A launch that exits 3 is a prompt for the
human: notify, and leave it.

## 5. Wait

Run `hc wait <address> --timeout 1800` for each live coordinator and fix worker, each as its own
background command. With none live, run `sleep 1800` in the background. On each wake, read the
final message of anything that settled with `hc read <address> --lines 200`, record it, and go
again from step 2. A coordinator that stopped short of its report is told to go on.

Send a `PushNotification` when something is parked, blocked at a prompt, held by a dead pool
holder, or stopped by the usage limit.

## 6. End

Stop when no coordinator or fix worker is live, nothing is eligible, no drain PR is open and no
issue you parked still carries `needs-info`. Until then, keep waiting: a merge or a returned label
is what unblocks the next spec.

Report each PR, each parked issue with its question, each spec that needs `/to-tickets`, each edge
you added, and every terminal and worktree under *Release* in `herdr-orchestrate`.
