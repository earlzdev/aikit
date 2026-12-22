---
name: worktree
description: Open or resume one planned milestone in a manual Git worktree, inspect worktree status, hand off a paused feature or prepare integration. Use for /aikit:worktree M12 or worktree status.
argument-hint: "M12 | status | prepare M12 | confirm M12"
---

# One milestone in one checkout

In Codex, read [the runtime contract](../../docs/codex-runtime.md).
Read [worktrees](../../docs/worktrees.md) for all modes and constraints.
Resolve AIKIT from the plugin containing this skill. Read the actual
`aikit.yml` and pass plan.path, plan.milestones if set, git.main and any
worktrees.directory, branch_prefix override as flags. Use an absolute plan
location only inside the current project. Operate from its Git root.

For a bare milestone run `"$AIKIT/bin/worktree" open M12` with those flags.
This request authorizes creating that local branch and checkout unless the
owner forbids it. Inspect the returned owner, phase, base, path and excluded
local changes. If already claimed by autopilot, show its status only.
Print an exact quoted cd command and how to start a new session there.
Never reuse the caller's broker, change its branch or start building on open.
If the feature lacks the planned text at its base, explain the discrepancy.
If it is refused as "no spec yet" or "not approved", nothing is opened: offer
`/aikit:plan M12` to write or approve the spec. Never add the mark yourself.
For status print each owner, phase, path and reason for waiting.

For other actions follow the matching section of the worktree guide. Opening
a checkout grants no authority to hand it off, commit, merge or delete it.
