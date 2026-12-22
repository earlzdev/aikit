# Adaptive build controller

The controller runs the implementation and independent review phase in one
Git checkout. It never approves a plan, changes its completion marker, grants
acceptance, stages, commits or publishes. Autopilot keeps the owner, design,
spec, acceptance and integration decisions outside this phase.

## Running it

Use the installed plugin's bin directory from the project root. Start on
a clean work branch after approval. Keep evidence ignored by Git. Enable the
[adaptive check registry](adaptive.md) only after inspecting its commands.
They execute locally with the caller's permissions. Freeze the approved spec
first when the project defines one. Install the matching CLI and authenticate
in the terminal. The Codex adapter runs codex-kit directly to avoid the
600-second broker limit. Use a project-authorized terminal when nested
sandboxes cannot start. Claude uses print mode with file tools, no shell
and a read-only tool list for review.

```sh
# Set KIT to the installed AIKit directory
"$KIT/bin/autopilot" run M12 --runtime codex --environment py312-lock7
"$KIT/bin/autopilot" status M12
"$KIT/bin/stats" M12
```

For Claude Code use --runtime claude. Choose an environment label covering
toolchain, dependency lock, ignored fixtures and stand revision. Repeat it
exactly on resume. Set models as in [model selection](models.md). An unmapped
Codex tier uses the CLI default with a tier-specific effort. Model lookup,
role outputs and token counters are recorded per call.

The controller reads plan.path and optional plan.milestones using the worktree
parser. Use the standard open milestone heading and numbered steps such as
`## → M12 — Title · approved 2026-12-22` and `### M12.1`. Without the approval in
the heading the run does not start. Resolve dependencies first. Use --pause-after M12.1
for an owner decision. Once approved, repeat the command without that option.
The controller validates the whole reviewed prefix before advancing. Paused
time is excluded. A repeat on a completed run revalidates the evidence without
launching roles. For a standalone task use a unique ID and an ignored task file
under the project, for example
`bin/autopilot run M12.fix1 --task .acceptance/fix.txt --runtime codex --environment py312-lock7`.
The standalone command uses the smaller of the develop and fix caps.

## What runs

1. A fresh classifier forecasts every step. Invalid advice stops execution.
   Run the forecast checks before editing unless the previous reviewed tree
   already passed all of them. Preserve any stricter project baseline.
2. Start a builder using the resolved model and effort. Capture the step
   independently of earlier uncommitted changes. A blocked role (`BLOCKED:`, for example a
   question the spec does not answer), changed
   policy or freeze, unchanged output or repeated tree stops the run.
3. Classify the actual scope. Only an explicit spelling task passing the
   single-word prose test may reuse a forecast. Apply the registered check
   minimums. A failed check may go back to the builder. A repeated failure
   of the same check set stops the loop. Escalation can change the builder
   model, in which case a new session takes over with the existing evidence.
4. Send the actual diff and check record to a fresh independent reviewer.
   Apply verdict review and the cap. Require verified continuity across steps.
   Hand off only after status reviewed. A later source change invalidates
   that evidence. Recheck all applicable gates before release.

## Limits and progress

Optional settings inside the existing adaptive block, shown for one step:

```yaml
adaptive:
  enabled: true
  controller:
    max_calls: 12
    max_tokens: 2000000
    seconds: 3600
    classifier_seconds: 90
    role_seconds: 1200
    max_builds: 3
    jobs: 1
```

The first three defaults scale with the number of steps. Explicit values
apply to the entire run. The build cap applies to each step. Only checks
declared parallel can overlap. No timeout triggers an automatic retry.
The deadline limits role and check execution. Token usage is checked between
calls and includes cached input and output, counting cumulative Codex sessions
once. A single call can exceed the remaining allowance. Missing usage blocks
a metered run. Set max_tokens to zero to disable this one limit.

Inspect `<evidence>/M12/controller/progress.json` for the latest phase,
limits, role paths and stop reason. Use notes.md for step summaries and
links to the review reports. A stopped or interrupted run keeps its source
edits and evidence. Inspect those before recovery. There is no automatic
mid-step replay. Resolve blockers and reconcile unfinished work with an
independent review before starting a new clean run. Keep old evidence.
The status command reports recorded state without revalidating the tree.
