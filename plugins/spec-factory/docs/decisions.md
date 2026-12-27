# Decisions

The process is the same in every repository. Only commands, paths and a few rules differ, and
those live in each repository's config.

## Backends

- Runs a person watches use the Herdr app. There is no second backend.
- The plugin has two unattended jobs, both in Herdr terminals: the backlog lane, which your
  scheduler starts, and `drain`, which you start. Jobs that run headless `claude` are outside this
  plugin.

## The loop

- One worktree and one worker per ticket, launched with `/mattpocock-skills:implement #N`.
- A ticket shows test-first work, a named mutation that failed and a passing gate.
- Review follows risk. A sensitive ticket in a spec run gets a review of its own, and every spec is
  reviewed whole before its PR. A ticket with its own PR is always reviewed, except a backlog one.
  A backlog ticket that turns out sensitive is parked: an unattended run does not review its way
  past a wrong label.
- A review is a second session. In the builder's session it would run at its largest context.
- A ticket is sized to finish under about 150k tokens of context. A larger one is split.
- A spec lands verified fast-forwards on one integration branch and opens one PR.
- A person merges every PR. Every change goes through a PR, documentation included.
- Commit subjects and PR titles are Conventional Commits. This is an instruction, with no hook.
- A spec closes only when all its tickets landed. Otherwise the PR says `Part of #N`.
- A script lands each worker. No agent does it by hand.
- Small tickets share a PR, up to about 400 changed lines and 10 files.
- Fix workers run on the sensitive tier. Routine work runs on Sonnet at medium effort, and the
  coordinator needs no more than Sonnet.
- One lease command orders the use of a shared stack.
- Findings outside a ticket go in its issue comment, with the `has-followups` label.
- Branches are `fix/`, `feat/` or `chore/`.

## Drain

- GitHub is the only tracker. `drain` keeps no plan page or board: order is the native blocked-by
  edges, and status is the issues and PRs.
- `ready-for-agent` on a spec is the approval to build it, plan and described schema changes
  included. `to-spec` applies the label when it publishes, so publishing approves. A second label
  was rejected, to work with `mattpocock-skills` as it is.
- One drain session starts a coordinator per spec. One session supervising every worker would fill
  its context within a day.
- A question parks: a comment, and `needs-info` in place of `ready-for-agent`. Drain's sessions
  comment as the user, so a reply cannot be told apart by its author. The label change can.
- A session-wide cap cannot be an instruction when coordinators launch on their own, so the shared
  limit is a counted pool in `factory-stack`.
- Stacking goes one spec deep. It takes the wait for each merge off the longest chain and keeps a
  review fix to one branch above it. The stacked branch merges the default branch after a squash
  merge, so nothing is force-pushed.
- `drain` never merges into the default branch and never answers a permission dialog.
- Usage is read from a file the user's statusline writes, the one place Claude Code gives it.
- A restart is by hand. `drain` rebuilds from GitHub, `hc ls` and its state file.

## The plugin

- The repository is the `mattg-skills` marketplace, and each plugin has its own folder under
  `plugins/`. `bin/` puts the commands on the Bash tool's path.
- Neither manifest sets a `version`, so each commit on `main` is an update. CI on `main` is what
  protects the machines that update.
- `claude plugin validate --strict` treats a missing `version` as a failure, so
  `.github/validate.py` runs it and allows that one warning.
- Nothing is pinned: no version, ref or sha.
- The config comes from the default branch, never from a worker's worktree.
- A repository's tool environment is named in its config, as a `[shell] prefix`. The plugin does
  not detect one, so it is not tied to any tool manager.
