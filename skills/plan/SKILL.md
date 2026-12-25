---
name: plan
description: Keep the long-term plan (spec/PLAN.md, a list of milestones) and write the spec of the milestone that comes next — behaviour, technical design, steps, and an explicit yes or no on acceptance — for the owner to approve before anything is built. Use before building anything larger than one step, and to keep the plan honest as work lands.
---

# plan — break the work into milestones a machine can finish and a person can check

In Codex, first read [the runtime contract](../../docs/codex-runtime.md).
Its dispatch, model, binary discovery and Git-mode rules replace Claude-specific
operations below. Explicit owner restrictions always take precedence.

<!--
WHAT: authors and maintains the plan file every other aikit skill reads.
WHY:  autopilot needs a unit of work with an end. "Build the feature" has no
      end; a milestone with a written Behaviour section does. The checklist is not
      bureaucracy — it is the acceptance agent's only specification, and the
      only thing that makes "done" a fact rather than an opinion.
HOW:  §1 shape, §2 how to split, §3 the two gates, §4 keeping it honest.
-->

Read `aikit.yml` first: `plan.path`, `plan.milestones`, `plan.markers`,
`language`, and whether there is a `spec` block. The plan is written in
`language` — it is a document for the owner, not for a model.

## 0. The plan and the specs

Two documents, for two questions:

- **The plan** — what we are building and in what order. A long-term list: one
  line per milestone, readable in a minute.
- **The spec of a milestone** — how that milestone must behave, how it is
  arranged, and the steps to build it. This is what the owner approves, what is
  reviewed before the build, and what the code is judged against.

**Write the spec when the milestone is next, not when it enters the plan.** A
milestone three ahead is one line; written out now, it would be rewritten after
the first two land. Autopilot builds approved specs without stopping, and stops
for approval at the first milestone that has none.

**Out of order, when the owner asks for it** — `/aikit:plan M5`, or
`/aikit:plan M4 M5 M7` to build them in parallel or in one long run. Write those
specs and no others:

- **Say what each one stands on.** Add the [scheduling lines](../../docs/worktrees.md)
  under the "why": `Depends on:`, `Capabilities:`, `Resources:`. Read the code
  and the plan's lines before it to fill them in. Two milestones that change the
  same part of the product share a capability, and then they do not run together.
- **If it needs a milestone that is not built yet**, say so before writing. The
  spec would describe code nobody has seen, so offer to write it later. If the
  owner still wants it, `Depends on:` holds it back until that one lands.
- **Compare the specs with each other**, and with every other open spec: the same
  rule stated two ways, the same stored data changed twice. Settle it in the
  text, or ask.
- **Each spec has its own review and its own yes.** Reviews may run at the same
  time, one reviewer per spec. An approval of one says nothing about the others.
- Tell the owner which of them can run in parallel, which cannot, and why.

The `spec` block in `aikit.yml` and the `spec` skill are about the *diagrams*
that illustrate a spec. A project without them still has specs.

Where they live:

- **`plan.milestones` set** (what `init` writes for a new project, e.g.
  `spec/milestones`) — `plan.path` is an **index**, and each milestone lives in
  `<plan.milestones>/M<n>.md` with exactly the shape §1 describes. A plan that
  grows to hundreds of milestones stays one screen to read, and an agent opens
  only the milestone it works on.
- **`plan.milestones` absent** — every milestone is a section of `plan.path`,
  as before. Nothing changes for a project that already works this way.

The index carries the general rules (§4) and one line per milestone, with the
same status glyph its heading has:

```markdown
# Plan

## General rules for every milestone below
- …

## Open
- → M3 — Kid earns bonus minutes for a task · [M3](milestones/M3.md)
- → M4 — Parent sees a weekly report

## Done
- ✅ M2 — Parent creates tasks · 2026-12-01 · [M2](milestones/done/M2.md)
```

M4 has no link because it has no spec yet. Writing the spec adds the link.

When a milestone closes, its file moves to `<plan.milestones>/done/` and its
line moves under "Done" — in the same commit as the work. The file itself is
never rewritten after it closes: it is the record the acceptance agent was
judged against.

Whoever reads "the milestone" — autopilot, acceptance-loop — reads the
milestone's own file when `plan.milestones` is set; `plan.markers` match inside
it exactly as they match inside a single-file plan.

**Splitting an existing single-file plan** is a one-time change, done only when
the owner asks for it (`init` offers it): one file per `##` milestone section,
text unchanged, closed ones under `done/`, the general rules kept in the index,
`plan.milestones` added to `aikit.yml`. Commit it alone, so its diff is pure
movement.

For manual or parallel worktrees, identify dependencies, shared contracts and
scarce resources in the scheduling lines. Keep IDs stable in both plan formats. For spec.journeys link the proposed
capabilities and journey IDs in Behaviour instead of copying their cases. Require acceptance for behavior
changes. Keep the owner's scenario as extra context for the generated walk.

## 1. The shape

Two levels, and the distinction is load-bearing:

- **Milestone** (`##`) — a numbered chunk of user-visible change with its own
  Behaviour section. It is the unit that goes through acceptance and the unit
  that merges.
- **Step** (`###`) — a piece of a milestone that one pass of work can finish.
  It is the unit that goes through step-loop.

Milestones are numbered **`M<n>`** — M for milestone — and a step carries its
milestone's number with a suffix: `M57.1`, `M57.2`. On a project with no plan
yet, start at `M1`. Nothing parses the prefix, so a project that already
numbers differently keeps its own scheme; §"Producing a plan" step 1 says the
existing file wins.

**Before you write a spec, read [spec-format](../../docs/spec-format.md)**: every
section of `M<n>.md`, a whole example, and vague criteria next to checkable
ones. It is the authority on what goes where. [plan-format](../../docs/plan-format.md) is the same for the plan.

```markdown
## → M57 — A new client's file carries its card data · planned 2026-09-07 · approved 2026-09-08

**Product**
<Who needs it and why, and what is left out on purpose. 2–4 lines.>

**Behaviour**

S1. <title>
Given: <the starting state, with real numbers>
When: <one action>
Then: <one observable outcome; repeat the line for the next one>

Rules:
- <limits, refusals and what must not happen, one per line>

**Technical design**
Now: <how the part being changed works today>
Change: <the solution, or "no change">
Where: <files expected to change>
Alternative: <only a real one, and why it lost>
Diagrams: <only with a `spec` block>

**Contracts and data**
<API, schema, migrations, events, dependencies. Omit when none change.>

**Risks**
<what goes wrong → what prevents it. Omit when there are none.>

**Checks**
E2E: <tests by name and the scenarios they cover, or "none" and why>
acceptance: yes
<The owner's scenario, in words. Required whenever acceptance is yes.>

### M57.1 — The parser accepts the card block (S1)
### M57.2 — The web form writes it back
```

Section names are bold lines, never `##` headings: `bin/autopilot` and
`bin/worktree` cut the plan at `##`. A spec written before this format keeps its
own shape: its "Done when" is Behaviour, its **Architecture** line is Technical
design, its `**Spec:**` line names the diagrams.

**`· approved <date>` goes into the heading when the owner says yes, and only
then.** `bin/worktree` and the adaptive controller refuse to start a milestone
without it, so it is written exactly like this: a part of the heading, between
`·` marks, with the date. `утверждено <дата>` counts too. A change to
Behaviour, Technical design or Contracts and data after that removes it until the
owner agrees again. Correcting a path in `Where:` does not.

**Behaviour is for the owner and for acceptance, Technical design is for the owner
and the builder.** The first is written in what a person sees. The second is
written in the code's own names, after reading that code. Acceptance never gets the
second, so a rule stated only there is never walked.

**Technical design is specific, and stops at what is visible outside a module or
expensive to undo.** Name the modules, the key functions with their signatures, the
stored data, the transaction, the files. Leave private helpers and the inside of a
class to the builder: written here, they are out of date after the first step.
"No change" is right only when the milestone does none of these:

- adds, removes or splits a service, module or screen flow, or makes one depend
  on another it did not depend on;
- changes what is stored, or where and how: a new field or record type counts;
- changes a public API, or adds an external dependency;
- departs from the project's rules or from an earlier decision.

**No filler.** A line that cannot be wrong is cut. An optional section with nothing
to say is left out, not filled with "none expected".

Use the words from `plan.markers` rather than the English above: `done_when` is the
name of the Behaviour section, `acceptance` the acceptance line. The other section
names take the plan's language, as listed in spec-format, and so does the approval
mark (`· утверждено <дата>`). `Given:`, `When:`, `Then:` and `E2E:` keep that literal
form in every language.

**Mark state in the heading — `→` planned, `✅` done, each with its date — and
that glyph is not decoration.** It is what `plan.markers.milestone` keys on, so it
is what separates a milestone from a step and from an ordinary `##` section
like "General rules". A heading-level match alone (`^##+`) catches all three
and silently turns every step into a milestone, which costs exactly the
distinction §1 calls load-bearing. `→` and `✅` are what the shipped default
matches; a project that configures `plan.markers.milestone` differently uses
whatever its own regex keys on, and this skill follows the config rather than
the two glyphs named here. Finished
milestones stay in the plan — in the file, or in `done/` with a line in the
index. The plan is the project's history as much as its future, and a
milestone deleted after landing takes its reasoning with it.

## 2. How to split

**A milestone ends in something a person can see.** If you cannot write its
title as a sentence about what becomes true for a user, it is not a
milestone — it is a step, and it belongs inside one.

**Behaviour goes in Behaviour, work goes in the steps.** That section says
what a person gets, the rules and limits, what happens when something is
refused or fails. A step says what to build and in what order. A rule buried in
a step is one the owner approves without reading and acceptance never walks, so
the owner must be able to approve the behaviour from that section alone. State
each rule once: a step may point at it, not repeat it with its own wording.

**A step is one pass of work.** If a step needs its own plan, it is a
milestone. If two steps cannot be reviewed apart from each other, they are one
step.

Anchors, not rules: three to seven steps in a milestone is comfortable. One
step means the milestone was really a step. A dozen means it should have been
two milestones, and the second one will be re-planned by the time you reach it
anyway.

**Order milestones so each one could ship alone.** Autopilot stops on a
blocker, and what has landed by then should be worth having.

## 3. Two gates, and only two

**The spec gate.** Nothing is built until the owner approves its spec — behaviour
and architecture together. The plan itself needs a yes only on what is in it and
in which order. This is
the cheapest gate in the system and the one that prevents a fleet spending a
night building the wrong product. Present it, wait, and do not start on
an "obviously fine" one in the meantime.

**The acceptance line.** Every milestone carries an explicit yes or no, and
the answer is the owner's:

- **yes** — there is an interface a person walks through. Requires a scenario
  in words, right there in the milestone.
- **no** — nothing to click (a migration, a refactor, an internal contract).
  A deliberate answer, not a forgotten line.

**On a plan you are writing, propose it.** The owner has not seen the milestone
yet — that is what the gate in §4 is for — so there is no answer of theirs to
transcribe. Write the line you think is right, write the scenario if you wrote
`yes`, and list every acceptance line you proposed when you present the plan,
so the gate is where they are actually decided. Proposing is not deciding; the
plan is not approved until the owner says so.

**On a plan that already exists, do not touch it.** A milestone whose line is
missing gets a question, not a default: say it is missing and ask. A missing
line is never a default of "no".

## 4. Keeping the plan honest

- When a milestone lands, mark it `✅` with the date **in the same commit** as
  the work. A plan updated later is a plan nobody trusts.
- When reality diverges from the plan, edit the plan and say what changed and
  why — do not quietly build something else. If the project keeps a decisions
  log, the reasoning goes there and the plan links to it.
- Findings that arrive after a milestone is done become a NEW milestone, not an
  edit to the finished one. A closed milestone's text is what the acceptance
  agent was judged against; rewriting it destroys the record.
- A "general rules" section at the top of the file, for constraints that apply
  to every milestone below, saves repeating them in each one. It is a `##`
  heading with **no status glyph**, so it is not a milestone and needs no
  Behaviour and no acceptance line — that is the case the status-glyph marker
  exists to exclude.
- **Commit the plan when you write it**, before the approval gate. A plan that
  exists only in a conversation is lost with the conversation. The commit is
  not the approval: approval is the owner saying yes, and `autopilot` asks when
  it cannot tell that it has one.
- **`E2E:` may say `none`** — but say which `none` it is. "This project has
  no end-to-end suite" and "this milestone needs no e2e" read identically and
  mean different things, so name the gate that does apply instead of leaving a
  reader to wonder whether a suite was forgotten.

## Producing a plan

1. Read the existing `plan.path` if there is one — the numbering, the wording
   and the conventions in it beat anything suggested here. If you were given
   nothing to plan, read that file and ask the owner what comes next. Never
   invent a plan for a project that did not ask for one.
2. Ask whatever you genuinely cannot infer. Scope, ordering and the acceptance
   line are the owner's; structure is yours.
3. **The plan**: a line per milestone, in order, each ending in something a
   person can see.
4. **The spec of the next milestone** (§1), or of the ones the owner named (§0,
   out of order). Read the code it touches and the project's rules before you write the
   Technical design: `Now:` and "no change" are claims about that code. With
   `plan.milestones` set the spec is its own file, linked from the plan (§0);
   without it, a section of the plan file. Do not draw the diagrams here. The
   `spec` skill draws them when the milestone opens.
5. **Have the spec reviewed**, unless `review.spec` is `off` or there is a
   `spec` block (then the `spec` skill does it, with the scenarios drawn).
   Follow [spec-review](../../docs/spec-review.md). You wrote it, so you are the
   last one to see what it leaves out.
6. Present it for approval: the review's questions first, then the behaviour,
   the technical design with its contracts and risks, and the acceptance line you proposed. Do not start
   building. On a yes, put `· approved <date>` in the heading and commit.

Two things people ask that the shape above does not answer. **Numbering** on a
fresh plan starts at `M1`. **The plan commit** goes on the branch you are
already on: a plan is not a task and does not take `git.branch_prefix`, and
putting it on a branch of its own hides `plan.path` from anything reading the
working tree on `main` — autopilot included.
