---
name: autopilot
description: Run the whole delivery pipeline unattended — plan into milestones, then for each milestone work its steps through step-loop, put the finished milestone through acceptance-loop, close it out and take the next one. Stops on a real blocker rather than guessing. Use when the owner wants work to continue without being asked about every step.
---

# autopilot — the pipeline, running without someone watching it

In Codex, first read [the runtime contract](../../docs/codex-runtime.md).
Its dispatch, model, binary discovery and Git-mode rules replace Claude-specific
operations below. Explicit owner restrictions always take precedence.

<!--
WHAT: the driver that strings plan → (spec draft) → step-loop → (spec sync)
      → acceptance-loop → close into one unattended run over a plan's
      milestones. The spec phases exist only with a `spec` block.
WHY:  each phase already exists and each is independently sound. What was
      missing was the thing that runs them in order without a person
      re-deciding at every seam, and — more importantly — a written boundary
      for what it may decide alone. An unattended loop with no boundary
      eventually merges something nobody agreed to.
WHY it dispatches rather than builds. Autopilot used to write every line of
      every step itself, which meant one conversation holding twenty diffs,
      every verify run and every review report by the end of a plan. What each
      turn re-sends grows with the whole run, so the last milestone of a plan
      costs several times the first for the same work. Now the building happens
      in a held implementer per step and the reviewing in a fresh reviewer per
      round; autopilot sees summaries and verdict lines. Same work, bounded
      context — and the thing that decides a step is done is no longer the
      thing that wrote it.
HOW:  §1 preconditions, §2 the loop, §3 what it decides alone, §4 what stops
      it, §5 how it leaves the repo.
-->

Read `aikit.yml` first. If it is not there, stop and run `/aikit:init` — do not
improvise the values.

## Select execution mode first

For `--parallel N`, follow [worktrees](../../docs/worktrees.md). Read the
plan and YAML in the caller's checkout. The scheduler starts only milestones
whose spec is approved and names the reason for every other one: pass on "no
spec yet" and "not approved", and offer `/aikit:plan M<n> M<m>` to prepare them.
Pass the configured plan, split directory, target and workspace flags to
`bin/worktree schedule --parallel N`. Inspect the preview. Then repeat with
`--runtime claude` or `--runtime codex` matching this session. Keep the controller
alive, report paused workers, and process ready candidates serially using
the integration procedure there. Reschedule after confirmed integrations.
If no eligible work remains, report dependencies and owner actions. Return
without entering the ordinary sequential loop. Respect branch restrictions.

For `--feature M12` or AIKIT_MILESTONE, operate on that one ID only. Verify
checkout, approved text, runtime binding, namespace and isolated resources
as described in the worktree guide. Stay on the assigned branch. Skip branch
creation and refuse unexpected unrelated edits. Resume only from verified
evidence. Execute A through C2 and verify_all. Leave the proposed overlay
unpromoted. Return ready for integration without marking the shared plan done,
opening a PR, merging, taking another milestone or scheduling other workers.
In a CLI worker end with AIKIT_READY alone on the last line only on success.

With spec.journeys, follow [the journey procedure](../../docs/journeys.md).
A changed journey requires acceptance. Stop for plan correction if it says no.
Verify approval at every resume. In ordinary mode promote after final gates and
verify_all, before changing the plan in D. No promotion during feature work.

## Opt-in verification policy

With adaptive.enabled true, [the Python controller](../../docs/controller.md)
owns phase B in each checkout, including feature workers. After A, A1 and A2
invoke bin/autopilot run once for the milestone. Wait for its exit without
model polling. Use the runtime of the current session. Never dispatch
individual phase B roles, retry failures manually or switch to the generic
loop to bypass a stop. Require reviewed status covering every approved
step before B2. Copy the controller notes and unresolved Medium/Low findings
to the tracker. Preserve owner stops with --pause-after. Explicit baseline,
acceptance, integration, spec and final verification mandates still apply.
Use controller evidence for the targeted baseline in §1 and recheck
bin/adaptive close before D on the unchanged tree. Changes after handoff
require separate review and full verification. Include bin/stats results
and missing measurements in the summary.

## 1. Before the first line of work

Check all of these, and stop on any that fails. They are cheap, and each one
has produced a wasted night somewhere:

1. **The next milestone has an approved spec.** A program decides, not you:
   `"$AIKIT/bin/worktree" approved M<n> --plan <plan.path>`, with
   `--milestones <plan.milestones>` when set. Exit 0 → build. Anything else →
   nothing of this milestone is built: invoke the `plan` skill for it and stop
   at its gate. Autopilot never approves a spec it wrote. Only when the owner
   already said yes to this exact text, in words you can quote, put the mark in
   the heading, commit it, and run the check again. A plan that numbers its
   milestones some other way than `M<n>` is not readable by the command: look
   for the same mark in the heading yourself.
2. **The working tree is clean**, or its changes are yours from an earlier run.
   Unrelated uncommitted work is the owner's; do not build on top of it and do
   not stash it away.
3. **You are on a work branch**, not `git.main`. Create
   `<git.branch_prefix><milestone>` if you are not.
4. **The zone verify commands run.** In adaptive mode the controller checks each baseline before editing. Otherwise run `verify_all` on untouched
   code — output to a file, read the tail or the failures, never the whole
   green suite. A suite that was already red makes every later review round
   meaningless — report it and stop.

State the milestone you are starting on, and the stop conditions from §4, in
one message before you begin. That message is what the owner reads when they
come back to a stopped run.

## 2. The loop

**You dispatch; you do not build.** Every line of code in an autopilot run is
written by an implementer agent inside `step-loop`, and judged by a reviewer
that cannot edit. You read the plan, hold the ledger, run the gates, commit and
report. Doing a step yourself "because it is small" is the failure this
structure exists to prevent: it puts the author and the closer back in one
head, and it is how the run's context grows until the last milestone costs
several times the first.

Keep out of your own context, deliberately: diffs, file contents, full verify
output, and agent transcripts. If you find yourself reading a diff, the thing
that needed it was the reviewer.

For each milestone in plan order, oldest unfinished first:

**A. Open it.** Run the approval check of §1 for this milestone. Read the milestone whole — every section of the spec, the steps,
the acceptance line and the scenario. If the acceptance line is missing, stop
and ask (see the `acceptance-loop` skill: a missing line is not a "no").

**A1. The spec review — only without a `spec` block**, and unless `review.spec`
is `off`. Follow [spec-review](../../docs/spec-review.md) for this milestone
before its first step, unless its record already covers this text and this code. With a `spec` block the review is part of A2.

**A2. The spec draft — only when `aikit.yml` has a `spec` block.** Invoke the
`spec` skill, §2: the scenarios are drawn before any code, and with
`spec.gates.draft: owner` (the default) the run stops here until the owner
approves them — that stop is the gate working, not a blocker. Resuming a run
whose `<tracker>/<milestone>/spec-draft.md` already exists and was approved
skips the drawing. Then §3: freeze the spec for the build.

**B. Each step, through step-loop.** In adaptive mode use the controller
above and continue at B2. Otherwise for every `###` step in order, invoke the
`step-loop` skill with:

- the step as the task, verbatim;
- `review.rounds.develop` as the cap;
- **who builds: delegated** — always, without exception. Unattended is exactly
  the case the delegated mode exists for;
- with a `spec` block: the **spec guards** (`spec` §1) and the path
  `<tracker>/<milestone>/spec-deviations.md`, so the implementer builds to the
  approved scenarios and reports where it cannot, and the reviewer treats an
  edit to a guarded path as High.

`step-loop` runs **in your own context** — it is a procedure, not a subagent —
so nothing evicts a step's working detail for you. What you keep past a closed
step is the outcome and the carry-over list, and that is all. The reviewer
reports you forwarded during its rounds, the implementer's file lists, the
verify results: let all of it go. And no agent outlives the step: `step-loop`
Phase 4 stops every one it spawned before it reports, and the report says how
many were still running. A report without that line skipped it — close them
before opening the next step, not after. A step that ends "stopped at the round
cap" or "stopped on reviewer disagreement" ends the milestone too — go to §4.

**Step notes.** Each step's implementer is a fresh agent that has not seen the
earlier steps of this milestone, so what they established — a helper to reuse, a
convention to match, a decision not to relitigate — travels in a file rather
than in a held agent: re-readable, free between steps, and it survives a stopped
run. Pass `<tracker>/<milestone>/step-notes.md` to **every** step-loop of this
milestone, the first one included; `step-loop` Phase 4 does the writing, and the
path is well defined before the file exists.

**Carry-over, in the same breath.** As each step closes, append that
step-loop's Medium and Low list to `<tracker>/<milestone>/carry-over.md`. Do it
then, not at the end: §5's report cites this file rather than reciting it, and
by the end you will no longer be holding what it needed to say.

**B2. The spec sync — only with a `spec` block.** Once every step is clean,
invoke the `spec` skill, §4: thaw, one `spec-writer` makes the diagrams say what
the code does, and `bin/spec check --mode final` must pass. This is the only
time in the milestone the spec is reconciled — never per step.

**C. The milestone, through acceptance.** Once every step is clean (and the
spec synced):

- acceptance **yes** → invoke the `acceptance-loop` skill with the milestone's
  number, Product and Behaviour (never the technical sections or the steps),
  checklist, scenario and `acceptance.rounds` — plus the
  sync's **screens to capture**, when there is one. Its verdict decides whether
  this milestone may close.
- acceptance **no** → skip to D, and say in the report that this milestone
  closed without acceptance because the plan said so.

**C2. The spec review — only with a `spec` block.** The `spec` skill, §5,
writes `<tracker>/<milestone>/spec-review.md`: draft against final, and why
each difference exists. With `spec.gates.final: owner` stop here for the
owner; with `auto` (the default) go on and link the file in the report.

**D. Close it out.** Run `verify_all` or the eligible adaptive close gate. Read only the tail. Mark the
milestone `✅` with today's date in the plan **in the same commit as the
work** — in its heading and in the `plan.path` index when the plan keeps one
file per milestone (the `plan` skill, §1). With acceptance screens to keep,
copy each from `<evidence>/<milestone>/` into `<spec.c4>/screens/` under its
listed name, in the same commit. Commit, and open a PR when `git.pr` is true. Write one paragraph into
the milestone's tracker directory: what landed, how many review rounds, the
acceptance verdict.

By now that directory should already hold the two files the run wrote as it
went, rather than a recital assembled from memory at the end:
`<tracker>/<milestone>/step-notes.md`, appended as each step closed, and
`<tracker>/<milestone>/carry-over.md`, where each step-loop's Medium and Low
list went. §5 cites these; nothing else has to remember them.

**E. Take the next one** — if it has an approved spec; otherwise have the `plan`
skill write and review it, and stop for the owner. Keep the plan's order: when a
later milestone is already approved, say so in the report, do not jump to it.
And re-read the plan file before you do. A milestone
three ahead was written before anything was built; if what you just learned
changes it, say so and adjust it before starting rather than halfway through.

Announce each milestone as you open and close it. An unattended run that
reports only at the end is indistinguishable from a hung one.

## 3. What you decide alone

Everything the plan already settled, and everything below it:

- how a step gets implemented, which files it touches, how the code is
  structured — decided by the implementer inside `step-loop`, on your
  authority, without coming back to you;
- getting anything a reviewer or the acceptance agent finds fixed — by the
  implementer still holding that step, or by a fresh `step-loop` when the
  milestone's code is already finished;
- adding tests, fixtures, migrations and scaffolding a step needs;
- ordinary refactoring *inside* a step's own scope;
- retrying a flaky run once, and saying in the report that you did.

An acceptance finding is the one thing you send to a *fresh* `step-loop` rather
than to the implementer that built the step. The milestone's code is finished
by then, so there is no implementer left holding it, and a fix arriving after
acceptance deserves a review round of its own.

You do not need permission for any of that, and asking about it defeats the
point of running unattended.

## 4. What stops you

Stop, keep everything done so far, and report. Never work around any of these:

- **The round cap is spent** — in review or in acceptance — with blocking
  issues open. The unresolved list goes in the report.
- **Ping-pong** — a reviewer reversing an earlier round's finding. Both
  positions to the owner; do not pick a side by editing.
- **A blocking acceptance finding you disagree with.** Leave the code, state
  both positions. Only the owner lifts a block, and lifting is a written line
  (`acceptance-loop`, Phase 3).
- **The stand will not come up**, or a budget runs out mid-acceptance. That is
  "could not", never "good".
- **The plan is wrong** — the milestone as written cannot be built, or turns
  out to mean something else. Say so. Do not build your own interpretation of
  it. A spec deviation that changes what a person sees, or a rule the owner
  approved in the draft, is this case too.
- **The spec review left a question for the owner**, or its cap is spent. Ask
  with the options and the recommendation; build nothing of this milestone
  until the answer is in the spec.
- **An implementer stopped with `BLOCKED:`** on behaviour or
  architecture the spec does not settle. The question goes to the owner; never answer it to keep going.
- **A spec gate set to `owner`** — the draft before the build, the final review
  before the close. Not a failure: the run waits for the owner, and the report
  says which file to read.
- **The scope grows.** A milestone that turns out to need work the plan does
  not mention is a new milestone for the owner to approve, not a bigger one for
  you to finish.
- **Anything irreversible or outward-facing** that the plan did not name:
  touching production, deleting data, force-pushing, rewriting published
  history, rotating a credential, sending anything to a third party.
- **A secret would have to be read or written** to continue.

When you stop: the repo must be in a state the owner can look at. Stop any
agent still running first — `TaskStop` on the ids of the step or acceptance
round you were in — because a tree an implementer is still committing to is not
one anybody can look at. Then commit what is green, say what is uncommitted and
why, and never leave a half-applied fix behind an unexplained failure.

## 5. The report

At every stop — a finished plan, or a blocker — write the owner, in
`language`:

- which milestones closed, each with its review-round count and acceptance
  verdict;
- which milestone stopped the run, and on which of §4's conditions;
- everything still open — **by reference, not by recital**: each step-loop's
  Medium and Low list is appended to `<tracker>/<milestone>/carry-over.md` as
  the step closes, and each acceptance's "works, but awkward" findings beside
  it. The report cites those files with a count and the few that actually
  matter. Holding every Medium from every round of a whole plan in your head to
  list it at the end is what made the last milestone of a run the most
  expensive one;
- what you decided that the plan did not cover, so it can be disagreed with;
- the exact next action you would take if told to continue.

That last line is what makes a stopped run cheap to resume. Write it even when
the run finished cleanly.
