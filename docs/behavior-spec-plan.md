# Understand a feature quickly, then walk it in the product

Implementation and validation plan · 2026-12-19 · Claude Code and Codex

**Implementation status.** The [behavior index](examples/behavior/README.md),
[journey workflow](journeys.md) and [worktree commands](worktrees.md) are in
the checkout. The cross-feature CLI tests live together in
`tests/test_delivery.py`, with a disposable product in `tests/fixtures/bonus.py`.
The original milestone criteria below remain open for live acceptance.
Model-free checks cover both launcher contracts, the Codex sandbox and
Claude plugin discovery. Still to measure are newcomer reading time and
the two live model-driven walkthroughs.

**Two ways to develop features.** M1–M5 establish the behavior and review
workflow. M6–M8 run it in isolated Git worktrees. Both modes use the same
milestone identity, approval records and integration checks.

| Invocation | What happens |
|---|---|
| `/aikit:worktree M12` | Create or locate M12 and show where to open a session. The owner drives it. |
| `/aikit:worktree M13` | Open a second independent feature without switching the first checkout. |
| `/aikit:autopilot --parallel 3` | Schedule up to three eligible autopilot milestones. Leave manual sessions alone. |

These are Claude Code spellings. In Codex, invoke the corresponding installed
skill with the same arguments. Ordinary autopilot stays sequential by default.

**Goal.** Give a newcomer two minutes to answer three questions about a feature.
Who does what? What happens in the ordinary case and when something goes wrong?
Where can I see the interaction or the last observed result? Treat two minutes as
a proposed usability target. Test it with someone unfamiliar with the feature.

**Start here → capability → journey → diagram or last walk → code if needed.**
The first screen shows a one-line purpose, actors, a small table of cases and
links. Keep implementation details in code, interactions in LikeC4 and the
reason for a consequential choice in an Architecture Decision Record (ADR).

## What the reader sees

**Bonus time** · A parent rewards a child for finishing a task.
Example for discussion. The numbers and offline policy are illustrative.

| Journey | Given | When | Then |
|---|---|---|---|
| J-1 · Earn minutes | Child has 5 min and an open task | Child finishes it and parent approves | Child sees 20 min and parent sees Approved |
| J-2 · Repeat approval | Same task already rewarded | A second parent approves from a stale screen | Both parents see Approved and child still has 20 min |
| J-3 · Offline | Child is offline | Child finishes a task and reconnects | Parent sees one request and child earns nothing until approval |

Select **J-2** to see its diagram, rule BT-4 and last walk. Before a runnable
product exists, it reads **Not run**. If the second parent cannot be set up,
it reads **Blocked**. A past pass stays attached to the revision actually tried.

**Example acceptance walk for J-2.** Start with 5 minutes. Open the same
pending request on two parent devices. Approve on the first. Observe 20 minutes
on the child's device. Approve from the still-open second screen, refresh both
parents and reopen the child's balance. Capture both approval states and the
balance before and after the retry. A balance of 35 is a failure even if both
parents saw success. The agent also explores beyond the scripted path.

## General rules for every milestone

- Write each expected outcome once, in the journey. Generate summaries and walk
  checklists from it. Keep optional setup and action details beside that journey.
  Reuse existing rule IDs across tests and diagrams. A journey can cover several
  rules and a rule can appear in several journeys.
- Separate current, proposed, approved and observed behavior. Keep the approved
  expectations fixed through review and acceptance. A mismatch becomes a defect
  or a new owner decision. Never rewrite the expectation to make a run pass.
- A project opts in. Keep existing plans, configured paths, test-derived rules,
  manual owner scenarios and projects without diagrams working. No mandatory
  OpenSpec installation. Use the same files and checks in both runtimes.
- Apply normal step review to each numbered step. The acceptance lines below
  describe how to validate aikit itself in a disposable example project.

```text
spec/
  README.md                         generated capability index
  capabilities/bonus-time/spec.md  current journeys and rule references
  architecture/system.c4           shared structural view
  architecture/decisions/          short ADRs when a choice needs explaining
  scenarios/                       LikeC4 interactions and screen links
  contracts/                       API contracts
  PLAN.md                           milestones and links to changes
  changes/M12/                     proposal, design if needed, delta, tasks, tracker
  archive/M12/                     approved change and delivery history
```

These are suggested paths for new projects. Keep today's C4 layout when needed
for LikeC4 discovery. A change links to the milestone for rationale and tasks
where those already exist. Store raw captures under the configured evidence root.

## → M1 — Read a feature in two minutes · planned 2026-12-19

Make a small example useful before building automation. Start with Bonus Time
and one unrelated capability so the reader has to find the right one.

### M1.1 — Define the shortest useful journey

Extend `docs/diagrams-format.md` and add a worked fixture. Use stable journey IDs,
a title, actor, Given/When/Then, rule references and optional diagram links.
Allow ordered actions for multi-actor flows. Mark unresolved outcomes as open
questions. A proposed behavior must never appear as an observed fact.

### M1.2 — Generate the index and check references

Extend `bin/spec` to render a compact Markdown index and validate IDs, links
and required fields. Keep generated output deterministic. Let init suggest a
first draft from existing diagrams, tests and product observations. Show
uncertainty for owner review. Leave unknown behavior open.

**E2E:** Add `tests/test_spec_journeys.py` for render, malformed cases,
duplicate IDs, unresolved references and an example without C4.

**Done when**
- A newcomer finds the ordinary outcome, duplicate case and diagram within the target time.
- The reader can tell what has never been tried without opening a test or tracker.

acceptance: yes
Start at the index with no briefing. Explain who grants time, whether two
approvals double it and which cases have been observed. Record time and wrong answers.

## → M2 — Review proposed behavior separately · planned 2026-12-19

### M2.1 — Preview a change against current journeys

Teach init, plan and spec-writer to propose additions, modifications, renames
and removals by stable ID under `changes/<milestone>/`. Render a before/after
view with affected rules, diagrams and open questions. Reuse milestone tasks.
Keep the current capability untouched. Preserve IDs on rename and retire deleted IDs.
Record the base commit and affected capabilities, rules, contracts and journeys
per change. Keep proposals separate so two branches can draft independently.

### M2.2 — Record approval and protect it across restarts

Save base revision, proposed files, approved snapshot and owner decision under
the tracker. Support uncommitted Codex work using content snapshots. Verify
the approved content independently before and after each step and on resume.
Keep Claude's early edit hook. Block drift on either platform, show the diff
and require a fresh decision for changed expectations. An existing draft alone
never proves approval. Keep any configured automatic gate explicitly labelled.

**E2E:** Add `tests/test_spec_changes.py` for stale bases, approval invalidation,
shell edits, resume without a commit and colliding proposals.

**Done when**
- A proposed 30-minute option appears beside the current 15-minute outcome.
- Restarting after an edit cannot silently approve it or change the current view.

acceptance: yes
Propose a new reward amount. Compare current and proposed behavior. Approve,
change the draft, restart and verify the owner sees what changed before work continues.

## → M3 — Turn approved journeys into real acceptance walks · planned 2026-12-19

### M3.1 — Build the acceptance brief

Generate a walk for each changed journey and select existing journeys affected
by shared rules. Show the selection to the owner. For removals, check that the
old behavior is gone. Include setup, actions, observable outcomes, capture needs
and any extra owner scenario. Preserve the existing done-when checklist and
exploratory probes. Exclude implementation paths, diffs, ADRs and review notes.

### M3.2 — Require evidence for each expected outcome

Extend acceptance-loop, the acceptance agent and `bin/verdict`. Compare returned
journey IDs and outcomes with the approved selection supplied independently.
Bind results to the tested build, approved snapshot and evidence. Display
Not run, Blocked, Failed or Passed. Mark prior results stale after relevant
changes. Missing setup or unavailable hands block required walks. A test name,
a diagram or a dry run cannot count as a product observation.

**E2E:** Add `tests/test_journey_walks.py` plus a disposable two-parent fixture
with a switchable double-credit bug. Reject missing, duplicate and stale results.

**Done when**
- The same journey can be read before implementation and walked later without rewriting it.
- An omitted retry, missing capture or double credit prevents acceptance.

acceptance: yes
Generate J-2 before starting the product. Confirm it says Not run. Run with
one parent unavailable, then with double credit enabled, then with correct
behavior. Inspect the evidence for Blocked, Failed and Passed respectively.

## → M4 — Close the loop and publish only verified behavior · planned 2026-12-19

### M4.1 — Wire review, fixes and final synchronization

Pass the approved journey and rule IDs to implementer and fresh reviewer.
Keep the implementer across fixes. Reject malformed or blocking review verdicts.
Persist round counts and unresolved issues. Send acceptance defects through a
fresh reviewed step. After fixes, refresh derived diagrams and contracts,
rerun spec checks and repeat full milestone acceptance against the new build.
Stop at the cap or on a disputed requirement. Preserve the approved outcomes.

### M4.2 — Promote and archive safely

Check the base again, final validation, required walks, verification and any
owner gate. Promote the approved delta, refresh the index and archive the
change with evidence links. Make interrupted promotion recoverable and repeatable.
In a feature worktree, stage the proposed result in the change directory only.
Reserve canonical promotion for integration (M8). Never infer permission to
commit or publish externally. Keep skipped acceptance
visible as unverified. Require acceptance for newly changed user journeys.

**E2E:** Add `tests/test_spec_delivery.py` for fix rounds, stale evidence,
conflicts, failed promotion and resuming twice.

**Done when**
- A failed walk leaves current behavior unchanged and the proposed change visible.
- A successful retry updates the capability once and preserves the earlier failure.

acceptance: yes
Follow a failed duplicate approval through repair. Interrupt before promotion,
resume twice and find the current result, the previous failure and one archive entry.

## → M5 — Prove the same workflow in Claude Code and Codex · planned 2026-12-19

### M5.1 — Bring existing projects along

Document opt-in adoption with a preview and no forced file moves. Exercise
legacy milestones without journeys, custom paths, localized markers and
projects without a spec block. Update runtime instructions and packaging.

### M5.2 — Run the same example on both platforms

Run the disposable fixture independently in Claude Code and local Codex.
Compare selected journeys, approval, role separation, interrupted review,
fix rounds, observed outcomes and archive contents. Record live results
separately from simulated tests. Report any unavailable runtime as unverified.

**E2E:** Run the full Python suite and record both live walkthroughs with versions.

**Done when**
- Existing projects retain their workflow until opt-in.
- Both runtimes expose the same behavior and reject the same broken example.

acceptance: yes
Open each finished project as a newcomer. Find the duplicate approval rule,
walk evidence and decision behind it. Compare answers and time to understanding.

## → M6 — Open and resume a feature manually · planned 2026-12-19

### M6.1 — Give each milestone one workspace

Add a worktree skill and shared Git helper. Resolve the approved milestone,
configured base and sibling worktree directory. Show the base commit and any
local changes excluded from it. Create a dedicated branch and worktree when
authorized. Support attaching an existing compatible worktree. Respect local
no-branch and no-commit constraints. Leave the caller's checkout untouched.

Use an atomic claim in shared Git metadata, keyed by project and milestone.
Record path, branch, owner mode and active session. Repeating the command
returns the existing location and status. Reconcile stale records against
Git and live workers before recovery. Never silently take over a manual run.

### M6.2 — Isolate a complete development session

Return the path and runtime-specific instructions for opening a session there.
Bind each Codex broker to its worktree and verify that binding before dispatch.
Keep freeze state, snapshots, role resumes, evidence and trackers scoped to
that checkout. Allocate separate ports, data stores and device leases as needed.
Report unavailable resources before starting an acceptance walk.

**E2E:** Add `tests/test_worktrees.py` using a disposable Git repository.
Cover concurrent claims, a dirty main checkout, an existing branch and restart.

**Done when**
- M12 and M13 can run in separate terminals without touching each other's work.
- Reopening M12 finds its edits, approval and evidence without launching a second builder.

acceptance: yes
Open M12 and M13, edit the same relative path differently in each, then reopen
M12. Verify both edits survive and the original checkout remains unchanged.

## → M7 — Schedule independent work with autopilot · planned 2026-12-19

### M7.1 — Select eligible milestones

Teach plan and autopilot to record dependencies and shared resources. Reject
cycles and unknown prerequisites. Treat `--parallel N` as a positive upper
bound on autopilot workers. Respect shared resource limits across both modes.
Skip manual claims, wait for integrated prerequisites and serialize overlapping
changes when independence is unclear. Show the reason for each waiting item.

### M7.2 — Run and recover each pipeline independently

Use the M6 helper for each worker. Keep the existing approval stops, review
rounds, acceptance and evidence per milestone. Report owner mode, phase,
blockers and review progress together. Pause one feature without blocking
unrelated work. On cancellation or disconnect, confirm workers have stopped
before releasing claims or resources. Preserve edits and resume from verified
state. Require explicit handoff to transfer a manual feature to autopilot.

**E2E:** Add `tests/test_parallel_autopilot.py` for scheduling, mixed ownership,
capacity, cancellation, stale workers and resuming without duplicate dispatch.

**Done when**
- A fourth eligible job waits while three autopilot workers are active.
- M14 waits for M12 and M13 to integrate even when a worker is free.
- Stopping autopilot leaves manually opened sessions running.

acceptance: yes
Keep M12 open manually. Start autopilot with three slots and several independent
features. Interrupt one, resume it and verify M12 was never dispatched again.

## → M8 — Integrate one verified feature at a time · planned 2026-12-19

### M8.1 — Validate the combined result

Serialize integration per target branch. In a disposable integration checkout,
compare the proposal with the latest target. Detect conflicting behavior even
when Git can combine the files. Escalate incompatible expectations. Run fresh
review, contract and architecture checks, verification and affected journeys
on the combined result. Recheck if the target advances before integration.

### M8.2 — Promote once and preserve unfinished work

Apply M4 promotion with the authorized integration. Without merge permission,
report ready for integration and retain the worktree. Mark dependencies
satisfied only when integration is confirmed. Offer cleanup only for an
inactive, clean, integrated worktree with retained evidence. Never force-remove
local edits. Exercise both manual and scheduled runs in Claude Code and Codex.

**E2E:** Add `tests/test_worktree_integration.py` for a semantic conflict,
moving target, interrupted promotion, refused merge and cleanup protection.

**Done when**
- Two individually passing features that break a combined journey cannot integrate together.
- The canonical index reflects only integrated changes and links to preserved evidence.

acceptance: yes
Develop M12 manually and M13 with autopilot. Make both pass alone and fail
together. Confirm the second integration stops, repair it and repeat the walk.
Check that M14 becomes eligible only after both integrations are confirmed.
