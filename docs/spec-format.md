# A milestone's spec: what goes into `M<n>.md`

One milestone, one spec, one file: `spec/milestones/M57.md`. It says how the
milestone must behave, how it is arranged, and in which steps it is built. The
owner approves it before the build, and the code is judged against it.

The list of milestones is the plan: [plan-format.md](plan-format.md). The
diagrams that can illustrate a spec: [diagrams-format.md](diagrams-format.md).

## The sections, in order

| Section | The question it answers | Required |
|---|---|---|
| Heading | What does a person get? Is it approved? | yes |
| Why | Why do this, and what is left out on purpose? | yes |
| Scheduling lines | What must be built first, and what may not run beside it? | only to run milestones in parallel |
| **Done when** | How does it behave? | yes |
| acceptance | Does somebody walk it by hand, and how? | yes: `yes` or `no` |
| **Architecture** | What changes that is expensive to undo? | yes, even as "no change" |
| **Diagrams** | Which scenarios are drawn? | only with a `spec` block in `aikit.yml` |
| **E2E** | Which end-to-end tests must be green? | yes, even as "none" and why |
| Steps | In what order is it built? | yes |

The owner decides everything down to Architecture. The rest is for the builder.

## A whole spec

```markdown
## → M57 — A user gifts points to a friend · planned 2026-09-07 · approved 2026-09-08

People ask to share points. The daily limit keeps one mistake from emptying an
account. Cancelling a gift is left out: support does it by hand.

**Done when**
- Ann gifts Bob 30 points: she has 30 less, he has 30 more.
- A person gifts at most 100 points a day (UTC), all receivers together. Exactly
  100 is allowed. A gift over the limit is refused whole: "Daily limit reached".
- The history shows who gifted whom.
- A gift does not raise the receiver's loyalty level.
- Refused, with nothing changed: not enough points, an amount of zero or less, a
  gift to yourself, an unknown or blocked user.

acceptance: yes
Ann opens Bob's profile, gifts him 30 points and sees her new balance. Bob opens
his history and sees the gift from Ann. Ann tries to gift 80 more and reads why
she cannot.

**Architecture:** a gift is two new records in `history`, with the date and the
other person; the limit is counted from them. Alternative: a counter per day,
which would store the same thing twice.

**E2E:** `test_gift_e2e.py`

### M57.1 — The backend moves the points and refuses what it must
### M57.2 — The daily limit
### M57.3 — The gift button and the history line
```

## How to write each section

**Heading.** `→` is planned, `✅` is done. The title says what a person gets, not
what is coded: "A user gifts points", not "Add GiftService". `approved <date>`
appears only when the owner has said yes. A program checks it: without the mark the
milestone does not start.

**Scheduling lines.** Right after the "why", and only when milestones are prepared
to run in parallel. The keys stay in English:

```markdown
Depends on: M55
Capabilities: gifts
Resources: device-1
```

`Depends on` is what must be built first, or `none`. `Capabilities` are the parts of the product
it changes: two milestones that share one do not run together, and one without
this line runs alone. `Resources` are things only one can use at a time: a phone,
a port, a migration.

**Done when.** One line, one thing that can be checked. Cover four kinds:

1. what a person gets when all goes well, with real numbers;
2. the rules and limits, including what happens exactly at the limit;
3. every refusal, and that nothing changes after it;
4. what must *not* happen.

| Vague | Checkable |
|---|---|
| Gifting works correctly | Ann gifts Bob 30: she has 30 less, he has 30 more |
| There is a daily limit | At most 100 a day (UTC); exactly 100 is allowed |
| Errors are handled | A gift to yourself is refused, no balance changes |

A rule that appears only in a step is in the wrong place: the owner approves
this block.

**acceptance.** `yes` when there is something a person can use, followed by how
they use it, in plain words. `no` when there is nothing to walk.

**Architecture.** "No change", or one to five lines: what changes and why this
way, with the alternative if it was a real one. It is about modules and what
depends on what, stored data, public API and external dependencies. No classes,
signatures or file lists: the builder settles those.

**Steps.** Each is one pass of work with its own review. A step says what to
build. It may point at a rule above and does not restate it.

## In another language

The words come from `plan.markers`. A Russian spec writes `**Готово, когда**`,
`приёмка: да`, `**Архитектура:**`, `**Диаграммы:**` and `утверждено <дата>`.
`**E2E:**` stays as it is.

The `plan` skill (`skills/plan/SKILL.md`) writes specs and holds the full rules.
What happens to a spec before the build: [spec-review.md](spec-review.md).
