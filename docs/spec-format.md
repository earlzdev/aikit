# The spec, by example

<!--
WHAT: the shape of `spec/` in a project that runs aikit with the `spec` block.
WHY:  the owner reads diagrams instead of code. Everything the code already
      knows is generated or checked against it; only what the code cannot say
      is written by hand — intent, the scenario across several codebases, why
      it was built this way, and the questions nobody has answered yet.
HOW:  the `spec` skill runs the draft → freeze → sync cycle; `bin/spec check`
      is the mechanical half; `agents/spec-writer.md` writes the diagrams.
-->

## What lives where

```
project/
├── CLAUDE.md                  how to work + a short "Product" section
├── aikit.yml
├── spec/
│   ├── PLAN.md                index: open milestones, then done ones
│   ├── milestones/
│   │   ├── M3.md              one milestone per file
│   │   └── done/M1.md, M2.md
│   ├── decisions/
│   │   └── 0001-bonus-counted-on-backend.md
│   ├── contract/
│   │   └── openapi.yaml       generated from code, or written first
│   ├── c4/                    only when diagrams were chosen at init
│   │   ├── system.c4          what the system is made of
│   │   ├── bonus-time.c4      the scenarios of one feature
│   │   └── screens/           screenshots the acceptance agent took
│   └── tracker/               per-milestone artefacts, committed
└── tests/                     test names carry rule IDs: the rules live here
```

| What | Written by | Checked by |
|---|---|---|
| scenarios (`c4/<feature>.c4`) | spec-writer, approved by the owner | `bin/spec check` |
| architecture (`c4/system.c4`) | spec-writer | LikeC4 validate, `metadata { path }` exists |
| contract | the code (`generated`) or the spec-writer (`contract-first`) | every endpoint a scenario names is in it |
| rules | test names: `BT-4: balance 0 → unlock` | every rule a scenario cites has a test |
| decisions | spec-writer, when a milestone chooses between alternatives | the owner |
| product context | init, once, in `CLAUDE.md` | the owner |

There is no prose rules file and no `project.md`. A rules file restates what
the tests already say and drifts from them; `CLAUDE.md` is loaded into every
agent anyway.

## Rule IDs

`<prefix>-<n>`: `BT-4` is rule 4 of the Bonus Time feature. Prefixes are listed
in `spec.prefixes`. An ID never changes and a deleted rule's number is never
reused. The same ID appears in three places: a scenario step (`· BT-4` or in its
notes), a test name (`test('BT-4: balance 0 → unlock')`), and, optionally, a
comment on the branch of code that implements it. `bin/spec rules` prints the
rule list straight from the tests.

Open questions are `Q-<n>`, numbered across the project, drawn as a red step.

## `c4/system.c4`

```
specification {
  element actor
  element system
  element container
  element component
}

model {
  parent = actor 'Parent'
  child  = actor 'Child'
  screenTime = system 'Screen Time' {
    kidApp = container 'Kid app' {
      metadata { path 'src/kid-app' }
      tasksScreen = component 'Tasks screen' {
        link ./screens/kid-tasks.png 'Screen'
      }
    }
    parentApp = container 'Parent app' {
      metadata { path 'src/parent-app' }
      reviewScreen = component 'Review screen' {
        link ./screens/parent-review.png 'Screen'
      }
    }
    backend = container 'Backend' {
      metadata { path 'src/backend' }
      api = component 'REST API'
    }
  }
}
```

## `c4/bonus-time.c4` — the scenarios, the part you read

```
views {
  dynamic view j1 {
    title 'J-1. Kid earns minutes for a task'
    variant sequence

    child -> screenTime.kidApp.tasksScreen 'taps "Done"'
    screenTime.kidApp.tasksScreen -> screenTime.backend.api 'POST /tasks/{id}/done' {
      notes 'BT-1: status → done. BT-2: a second tap changes nothing.'
    }
    alt {
      when 'no network' {
        screenTime.kidApp.tasksScreen -> screenTime.kidApp.tasksScreen 'queues the tap · BT-5'
      }
      when 'task deleted while offline' {
        screenTime.kidApp.tasksScreen -> child '❓ Q-3. What does the kid see?' {
          color red
        }
      }
    }
    parent -> screenTime.parentApp.reviewScreen 'approves'
    screenTime.parentApp.reviewScreen -> screenTime.backend.api 'POST /tasks/{id}/approve · BT-3'
  }
}
```

`npx likec4 start spec/c4` opens it; **Start** on a scenario walks it step by
step.

## `contract/openapi.yaml`

```yaml
paths:
  /tasks/{id}/done:
    post:
      summary: Kid marks a task done (BT-1, BT-2)
      responses:
        "200": { description: status=done }
        "409": { description: already approved }
```

Generated contracts are committed: the owner reviews the contract's diff, not
the routes.

## `decisions/0001-bonus-counted-on-backend.md`

```markdown
# 0001 — Bonus minutes are counted on the backend
Status: accepted · 2026-12-10
Context: a kid can change the device clock or reinstall the app.
Decision: the balance lives on the backend; the app only shows it.
Consequence: offline taps are queued; the balance updates after sync.
```

## A milestone with a spec

```markdown
## → M3 — Kid earns bonus minutes for a task · planned 2026-12-12

Why: kids ignore tasks without a reward. Minutes are counted on the backend,
not on the device (decision 0001).

**Spec:** scenario J-1 in c4/bonus-time.c4 — new; POST /tasks/{id}/done,
POST /tasks/{id}/approve; rules BT-1…BT-5.

### M3.1 — Backend marks a task done and adds minutes
### M3.2 — Kid app shows the new balance, works offline

**E2E:** `tests/backend/tasks.test.ts`

**Done when**
- the kid taps "Done", the parent approves → the balance grows by the task's minutes
- tapping "Done" twice adds the minutes once

acceptance: yes
The parent creates "Clean room, 30 min", the kid marks it done, the parent
approves, the kid sees +30 min.
```

## The cycle

```
draft    spec-writer draws the scenarios before the code   → spec check --mode draft
review   spec-reviewer reads the milestone's spec with its diagrams (review.spec)
approve  the owner reads the draft diff                     (spec.gates.draft)
freeze   bin/spec freeze — the hook denies edits to c4/, contract (contract-first)
build    step-loop per step; mismatches go to spec-deviations.md, not into the spec
thaw
sync     spec-writer makes the diagrams say what the code does → spec check --mode final
accept   acceptance walks the milestone, captures the screens the sync listed
review   the owner reads draft → final                      (spec.gates.final)
close
```

What `bin/spec check --mode final` fails on:

- LikeC4 does not validate;
- a scenario names an endpoint the contract does not have;
- a scenario cites a rule no test carries;
- an element's `metadata { path }` does not exist.

What it warns about: an endpoint no scenario shows, a tested rule no scenario
cites, a container with no path, an open question (`--strict` makes those fail).
Whether a scenario describes the behaviour *correctly* is not mechanical — that
is the owner's final review.
