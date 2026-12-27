# Unattended runs

`unattended` in a run skill's arguments means nobody reads the session while it runs. `drain` starts
such runs. Each section here replaces the matching step of the run skill and of
[`rules.md`](rules.md).

## Approval

The `ready-for-agent` label is the approval. Print the plan table and go on. It covers the spec's
tickets, and each architecture or schema change the spec describes. A change the spec does not
describe is a question. In the brief, say this in place of "The human approved this run's plan".

Build each ticket whole, at the size it was filed. Run every ready ticket at once.

## What to take

Take a ticket that carries `ready-for-agent` and was written by someone with write access. Someone
has write access when `gh api repos/{owner}/{repo}/collaborators/<login>/permission --jq
.permission` prints `admin` or `write`. Fill briefs from the issue's body and from comments by
people with write access only. Leave every other ticket open and name it in your report.

Use the repo's own label strings where `docs/agents/triage-labels.md` maps them, and create a
missing one with `gh label create`.

## Park

Wherever the run would ask, tell or wait for the human, park instead: a question with no written
answer, a premise that is false, a conflict with a recorded decision, a ticket at 12 hours.

1. Comment on the issue, starting `**Parked by drain:**`, with the question, the options, your
   recommendation and the branch that holds the work.
2. `gh issue edit <N> --remove-label ready-for-agent --add-label needs-info`
3. Send a `PushNotification` when the tool is available.
4. Carry on with every ticket the question does not touch.

Park the ticket. Park the spec only when the question covers all of it. The human answers in a
comment and puts `ready-for-agent` back.

## Prompts and permissions

Launch every worker with `--permission-mode auto`. A worker waiting at a trust prompt or a
permission dialog stays as it is, since answering is the human's: notify, name it in your report
and carry on. When only such workers remain, report and end.

## Pools and timed runs

A holder of a stack or pool slot with no live terminal stays in the queue: report it, and leave
`factory-stack drop` to the human.

A session that takes a timed performance run holds every slot for it, with `factory-stack -s <pool>
wait <name> --all` before and `release` after, and starts without asking the human to quiet the
machine. Put this in that ticket's brief. A result still over budget after the repo's rerun rule is
parked.

## Resuming

A spec may already have a run. Where `feat/<spec-slug>` exists and its PR is not merged:

- Reuse the branch and its worktree. The run ledger names the tickets that have landed.
- Wait on a live worker named for a ticket instead of launching another.
- A worker of this run whose terminal has fallen back to a shell is finished: `hc kill`, `hc rm`,
  then launch it again.
- Where the PR is already open, push to it and update its body with `gh pr edit`.

Where the branch's PR has merged, start `feat/<spec-slug>-2` for the tickets left.

## Stacked on another spec

With `base=<branch>` in the arguments, the spec builds on another spec's open PR. Make the
integration branch from `origin/<branch>`, and use `<branch>` wherever the run uses the default
branch: the merge of new commits, `factory-gate --base`, and the review base. Open the PR with
`gh pr create --draft --base <branch>` and name the earlier PR in its body.

## Final message

`drain` reads it: the PR link, each parked issue, each blocked terminal and each ticket that failed.
