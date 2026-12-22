---
name: spec
description: Keep the project's diagrams true — draw a milestone's scenarios as LikeC4 diagrams before the code (draft), freeze them while it is built, and reconcile them with the code once after the last step (sync), each gated by bin/spec check. Use when aikit.yml has a spec block; autopilot calls it around every milestone. Also `/aikit:spec check` to check the spec now.
---

# spec — the owner reads diagrams, so the diagrams must be true

In Codex, read [the runtime contract](../../docs/codex-runtime.md) first.
Use its package root, role dispatch, snapshots and Git rules instead of Claude
cache, TaskStop or commit instructions below. In local mode save draft and
final snapshots under ignored evidence with codex-kit snapshot. Use codex-kit
diff against the draft for the final review before changing HEAD. Keep only
spec paths in that review. Reference the saved snapshots in the tracker.

When spec.journeys is configured follow [journeys](../../docs/journeys.md).
Give the writer the milestone ID and overlay directory. Preview alongside
the diagrams and record the draft decision with journeys approve. Verify
the approved overlay on resume. Include capabilities and the change directory
in the freeze and keep behavior unchanged during diagram sync. For journey-only
projects verify the overlay even without diagrams or a contract.

<!--
WHAT: the draft → freeze → sync cycle around one milestone, and the manual
      `check` and `rules` commands.
WHY:  the owner wants to understand the system without reading its code. A
      diagram that silently drifted from the code is worse than no diagram.
      Two decisions follow:
        - scenarios are drawn BEFORE the code and approved, so the owner shapes
          the behaviour instead of discovering it;
        - they are frozen for the build and reconciled ONCE at the end, so no
          step rewrites them and nothing is synced twenty times a milestone.
HOW:  §1 inputs, §2 draft, §3 freeze, §4 sync, §5 final review, §6 by hand.
      The writing is done by the `spec-writer` agent; the mechanical check
      by `bin/spec`. This skill runs in the caller's context and stays out of
      the diagrams' contents, like step-loop stays out of diffs.
-->

Read `aikit.yml`: the `spec` block, `tracker`, `language`, `plan`. **No `spec`
block → this skill does nothing**, and every caller skips it.

Resolve `$AIKIT` exactly as `init` §5 step 3 does — `plugin_root:` first, then
`$CLAUDE_PLUGIN_ROOT`, then the cache glob.

## 1. The check command

Every phase below runs the same command, built once from the config:

```bash
"$AIKIT/bin/spec" check --mode <draft|final> \
  [--c4 <spec.c4> --likec4 "<spec.likec4, default: npx --no-install likec4>"] \
  [--contract <spec.contract.file>] \
  [--journeys <spec.journeys> --change <milestone>]  \
  [--tests <glob>]…          # spec.tests, one flag per glob
  [--prefix <P>]…            # spec.prefixes, one flag per prefix
  [--strict]                 # spec.strict: open questions fail a final check
```

Use --journeys for opted-in projects and --change only for an active overlay.
Run the final check after approval. Every journey rule needs a configured test.
Omit `--c4` when `spec.c4` is absent (a project without diagrams still gets its
contract checked), and `--contract` when `spec.contract` is absent. Exit 0 is
clean, 1 is findings, 2 is "could not read the inputs" — the diagrams do not
compile, the contract is missing. 2 blocks exactly like 1.

Send its output to a file. Hand the file to whoever needs it; read only the
`RESULT:` line and the error count yourself.

**The guards**, used by §3: `spec.c4`, `spec.decisions`, and
`spec.contract.file` only when `spec.contract.source` is `contract-first` — a
generated contract is the code's output, and the code is being written.

## 2. Draft — before the first step

Spawn the `spec-writer` agent (its model resolved by
[docs/models.md](../../docs/models.md) §3 — tier `top` unless the owner moved it)
with:

1. `mode: draft`;
2. the milestone's full text, verbatim;
3. the `spec` block's paths, `$AIKIT`, and the check command with
   `--mode draft`.

It writes the scenarios, runs the check, commits `spec: <milestone> draft`, and
reports. Record the draft in `<tracker>/<milestone>/spec-draft.md`:

```markdown
# <milestone> — spec draft
Ref: <commit>
<the spec-writer's report, verbatim>
```

`TaskStop` it. **Then the spec review**, unless `review.spec` is `off`: follow
[spec-review](../../docs/spec-review.md) for this milestone and its drafted
scenarios. The gate below sees the text after its fixes, and its questions are
presented first. An open question stops here even with `auto`. If a fix changed
the scenarios, the new draft commit replaces the ref.

Then the gate — `spec.gates.draft`, default `owner`:

- **owner** — stop and present the report: the scenarios to open
  (`npx likec4 start <spec.c4>`), new endpoints, new rules, open questions.
  Nothing is built until the owner says yes. Changes they ask for go back to a
  fresh `spec-writer` in draft mode with their words added to the brief; the
  new commit replaces the ref.
- **auto** — continue, and say in the milestone's report that the draft was not
  approved before the build.

**Open questions in an approved draft.** A step marked `❓ Q-n` is a case the
build must not decide. The implementer is told so (§3); if the owner answered
it at the gate, the answer goes into the draft first — never only into a brief.

## 3. Freeze — for the whole build

```bash
"$AIKIT/bin/spec" freeze <milestone> --guard <path>…     # the guards from §1
```

Save the token from `bin/spec verify-freeze` in the tracker and pass it to
each step. Run `bin/spec verify-freeze --expect TOKEN` before thaw and on
resume. A missing or changed snapshot stops the run. Show the changed paths
and reconcile with the owner before replacing the freeze. This content check
covers shell writes on both platforms. The following hook applies to Claude.

From now until §4, aikit's PreToolUse hook denies `Edit` and `Write` on those
paths, in every agent. It is a fence, not the whole wall — a shell can still
write — so the reviewer is told that a change to a guarded path in a step's diff
is High (`step-loop` passes the guards).

What the builders do instead of editing the spec: report **Spec deviations** —
each place the code has to differ from the approved scenario, and why. `step-loop`
Phase 4 appends them to `<tracker>/<milestone>/spec-deviations.md`. The
approved scenario is what each step builds to; a deviation is a fact for the
sync, not a licence to build something else. A deviation that changes what a
person sees or a rule the owner approved is "the plan is wrong" — `autopilot`
§4 stops on it.

A stopped run leaves the freeze in place on purpose — the build is not over.
`"$AIKIT/bin/spec" status` says whether it is on; `thaw` lifts it.

## 4. Sync — once, after the last step

```bash
"$AIKIT/bin/spec" thaw
```

Spawn a fresh `spec-writer` with `mode: sync`, the milestone's text, the draft
ref from `spec-draft.md`, the path to `spec-deviations.md` (it may not exist —
say so), `spec.contract.cmd` when the contract is generated, and the check
command with `--mode final`.

It reconciles, runs the check until it is clean, commits `spec: <milestone>
sync`, and reports. Then **run the check yourself** — the gate is your run, not
its claim — to `<tracker>/<milestone>/spec-check.txt`. `TaskStop` it.

- **exit 0** → write `<tracker>/<milestone>/spec-review.md` (§5) and go on.
- **gaps** (a promised rule with no code or no test, behaviour contradicting an
  approved rule) → these are build defects, not spec defects. Each goes to a
  fresh `step-loop` as a fix task, delegated, `review.rounds.fix` as the cap, the
  freeze back on for it; then sync again. At most `review.rounds.fix` such
  cycles, then stop and report — `autopilot` §4, round cap spent.
- **any other non-zero exit** after the spec-writer said clean → hand it the
  check output and ask it to finish. Its claim does not close the gate.

The sync's **screens to capture** list goes to `acceptance-loop` when the
milestone has acceptance.

## 5. Final review

`<tracker>/<milestone>/spec-review.md`, in `language`:

```markdown
# <milestone> — spec review
Draft: <ref> · Final: <ref>
Read: git diff <draft ref>..<final ref> -- <spec.c4> <spec.contract.file> <spec.decisions>
Open: npx likec4 start <spec.c4>

## Changed against the draft
<the sync's list, each with its reason>

## Warnings and open questions
<from spec-check.txt>
```

The gate is `spec.gates.final`, default `auto`:

- **auto** — continue; the file is there for the owner to read when they come
  back, and the milestone's closing report links it.
- **owner** — stop before the milestone closes and present it.

## 6. By hand

- `/aikit:spec check` — run §1's command with `--mode final` and show the
  result. Read-only.
- `/aikit:spec rules` — `"$AIKIT/bin/spec" rules --tests … --prefix …`: the rule
  list, straight from the test names.
- `/aikit:spec draft <milestone>` or `sync <milestone>` — §2 or §4 for a
  milestone you are working through without autopilot. Freeze and thaw are
  yours to call in between.
