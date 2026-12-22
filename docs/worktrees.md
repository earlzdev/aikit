# Features in separate checkouts

Use `/aikit:worktree M12` for one manual feature or `/aikit:autopilot --parallel 3`
to run independent features. In Codex invoke the installed worktree or autopilot
skill with the same arguments. Default autopilot stays sequential. Worktrees
require POSIX, Git, an existing base commit and permission to create local
branches and sibling directories. A manual checkout can also be attached.

## Plan

**Only an approved milestone can start.** Its heading carries `· approved <date>`
(or `· утверждено <дата>`), which the owner's yes puts there. `open`, `schedule`
and the adaptive controller refuse any other, and `status` says why: `no spec
yet`, or `not approved`. `bin/worktree approved M12` asks about one milestone.
To have several ready at once, prepare them out of order: `/aikit:plan M12 M13`.
A milestone that is only a line in the plan can still be named in `Depends on`.

Use ordinary milestone headings and the existing acceptance markers. Add these
optional metadata lines before the steps. Keep metadata keys in English, values
are comma-separated identifiers. Include shared contracts, migrations, ports
or scarce devices under Resources. One resource ID gives one exclusive lease.

```markdown
## → M12 — Bonus time · planned 2026-12-20 · approved 2026-12-22
Depends on: none
Capabilities: bonus-time
Resources: balance-api, device-1

## → M13 — Notifications · planned 2026-12-20 · approved 2026-12-22
Capabilities: notifications
Resources: device-2

## → M14 — Parent dashboard · planned 2026-12-20
Depends on: M12, M13
Capabilities: dashboard, bonus-time, notifications
```

The scheduler reads numbered M IDs with → or ✅. A split index uses
`- → M12 — Bonus time · [M12](milestones/M12.md)`. Its linked heading must
agree. Commit the approved plan to the local target before scheduling.
A worker refuses a different milestone body. Unspecified capabilities serialize
automatic work. Manual users can deliberately work on overlapping features in
separate checkouts. A shared exclusive resource still blocks a second claim.
Metadata expresses known conflicts. Review actual dependencies at integration.

## Run

Each command accepts `--plan spec/PLAN.md --milestones spec/milestones --base main`.
Omit `--milestones` for a single file. Defaults are PLAN.md and main. Skills
translate YAML to flags, including optional `worktrees.directory` and
`worktrees.branch_prefix` (`--directory`, `--prefix`, default `aikit/`).
Use relative plan paths. Run from the target checkout.

```sh
bin/worktree open M12
bin/worktree status
bin/worktree schedule --parallel 3
bin/worktree schedule --parallel 3 --runtime codex
# Or choose --runtime claude for Claude Code
```

The first schedule is a preview. Runtime mode starts separate CLI sessions,
which may incur model charges. Use the same runtime as the caller. Keep the
parent alive. A trusted local launcher may replace the runtime with
`--worker /absolute/executable` taking one milestone ID, exit zero for ready.
Never execute a launcher from untrusted plan text. The worker runs in its own
directory with AIKIT_WORKTREE, AIKIT_MILESTONE, AIKIT_PLAN and AIKIT_NAMESPACE.
The registry and logs live under the shared Git directory in aikit-worktrees.
Treat logs as private. Preserve the generated namespace in stand commands,
Docker project names and database names. Bind available ports dynamically,
use a separate seed and evidence directory, and lease a device before use.
If the project cannot isolate its stand, declare a shared exclusive resource
or block acceptance. A worktree does not isolate a global development server.

Use `open M12 --attach /existing/path` for an existing compatible branch.
A repeated open returns its location. For manual work start a new session there
and request `autopilot --feature M12`. Check the broker binding before use.
Never dispatch from a parent session into another checkout.

## Stop, resume and integrate

A worker stopping for a decision is paused. Review the log and final message paths in status and resolve the
decision before `resume M12` and another schedule. On a crashed controller,
inspect git worktree list, the log, broker and process state, then use
`pause M12` once the worker is gone. Claims survive interruption.
Only on explicit owner request, stop manual work and run
`handoff M12 --owner auto` or the reverse with manual. Stop if sessions are
still active. Never reclaim a manual workspace on a timer.

A ready feature awaits integration. Repeat scheduling after each confirmed
integration so newly eligible dependants can start. Work through one at a time.

1. With authorization, commit feature work including the proposed overlay.
   Run `prepare M12` from the target checkout. It opens a detached candidate,
   merges without committing and leaves conflicts for inspection. Keep main
   untouched. If a target moves, pause, retain the old candidate and prepare
   against the new target.
2. In the candidate, compare behavioral deltas, requirements, contract and
   architecture decisions against the latest base. Resolve real conflicts with
   the owner. Validate approval. Reapprove changed expectations before proceeding.
   Run fresh step review of the combined diff against the target, full verification
   including architecture checks, spec sync and affected product walks. Repeat
   review and walks after any fix. A failed gate stops integration.
3. Promote approved journeys in the candidate only after all gates pass.
   Update the milestone and index here. Commit the merge only with permission.
   Before dispatching a fresh final reviewer, record the candidate commit with
   `git rev-parse HEAD`. Review the combined diff against candidate_base. Run
   `bin/verdict review REPORT --ledger LEDGER --round N --cap CAP --expect-commit SHA`
   in the clean candidate. Keep the report and ledger outside the checkout
   or in ignored evidence. If fixes are needed, repeat the gates and review
   the new candidate. From the target checkout use
   `bin/worktree check-target M12 --review-ledger LEDGER` with that ledger's
   absolute path. This verifies the clean decision, commit, parents and base.
   With merge authorization
   fast-forward the target to the reviewed candidate commit. Otherwise stop
   ready for integration. No helper publishes or merges into the target.
4. `confirm M12` checks the candidate's parents and target ancestry. It records
   the completed integration. For an approved journey overlay, check-target
   also requires the promoted archive and the candidate's own passing walk. For an
   explicitly requested `cleanup M12`, first preserve evidence outside the
   checkout. Cleanup refuses even ignored files, leaves the branch and
   integration candidate intact, and never uses force.
