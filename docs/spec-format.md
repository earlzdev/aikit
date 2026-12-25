# A milestone's spec: what goes into `M<n>.md`

One milestone, one spec, one file: `spec/milestones/M57.md`. It says how the
milestone must behave, how it is built, and in which steps. The owner approves it
before the build, and the code is judged against it.

The list of milestones is the plan: [plan-format.md](plan-format.md). The
diagrams that can illustrate a spec: [diagrams-format.md](diagrams-format.md).

## The seven sections, in order

| # | Section | The question it answers | Required |
|---|---|---|---|
| 1 | **Product** | Why do this, and what is left out on purpose? | yes, 2–4 lines |
| 2 | **Behaviour** | What happens, in which situation? What is refused? | yes |
| 3 | **Technical design** | How does it work now, what changes, and where? | yes, even as "no change" |
| 4 | **Contracts and data** | Which API, schema, migration or event changes? | when one does |
| 5 | **Risks** | What can break, and what prevents it? | when there is one |
| 6 | **Checks** | Which tests must be green? Does somebody walk it by hand? | yes |
| 7 | Steps | In what order is it built? | yes |

Leave out an optional section that would be empty. Section names are bold lines,
never `##` headings: programs split the plan at `##` and the steps at `###`.

## A whole spec

```markdown
## → M57 — A user gifts points to a friend · planned 2026-09-07 · approved 2026-09-08

**Product**
People ask support to move points to a friend. Cancelling a gift is left out:
support does it by hand.

**Behaviour**

S1. A gift goes through
Given: Ann has 50 points, Bob has 10
When: Ann gifts Bob 30
Then: Ann has 20, Bob has 40
Then: both see the gift in their history, with the other person's name

S2. The daily limit
Given: Ann has 500 points and has gifted 80 today
When: she gifts 30 more
Then: she reads "Daily limit reached" and no balance changes

Rules:
- At most 100 points a day (UTC), all receivers together. Exactly 100 is allowed.
- Refused, with nothing changed: not enough points, an amount of zero or less, a
  gift to yourself, an unknown or blocked user.
- A gift does not raise the receiver's loyalty level.

**Technical design**
Now: only `PointsService.apply()` changes a balance, one user at a time. The level
is recounted from every positive `history` record.
Change: `PointsService.gift(sender, receiver, amount)` writes two `history` records
in one transaction. The limit is the sum of today's `gift_out` records. The level
recount skips `gift_in`.
Where: `points/service.py`, `points/levels.py`, `api/gifts.py` (new),
`web/profile/GiftButton.tsx` (new)
Alternative: a counter per day. Rejected, it stores the same thing twice.

**Contracts and data**
- `POST /gifts {to, amount}` → 201 `{balance}` · 409 `daily_limit` | `not_enough`
  · 422 `bad_amount` | `bad_receiver`
- `history.peer_id`: nullable, refers to `users`. Old rows stay null, no backfill.
- `history.kind`: new values `gift_in`, `gift_out`

**Risks**
- Two gifts at once pass the limit together → lock the sender's row before the sum.
- An old client meets an unknown `kind` → it already shows those as "Other".

**Checks**
E2E: `test_gift_e2e.py` covers S1 and S2
acceptance: yes
Ann has 200 points. She opens Bob's profile, gifts him 30 and sees her new balance. Bob opens
his history and sees the gift. Ann tries to gift 80 more and reads why she cannot.

### M57.1 — `gift()`, the migration and the refusals (S1)
### M57.2 — The daily limit and the lock (S2)
### M57.3 — The endpoint, the button and the history line
```

## How to write each section

**Every line must be able to be wrong.** "The solution is reliable and easy to
extend" cannot be checked against anything, so it goes. No introductions, no
retelling of one section in another.

**Heading.** `→` is planned, `✅` is done. The title says what a person gets, not
what is coded: "A user gifts points", not "Add GiftService". `approved <date>`
appears only when the owner has said yes. A program checks it: without the mark the
milestone does not start.

**1. Product.** Who needs it, and what is deliberately not done. The acceptance
agent reads it to tell an omission from a bug.

The scheduling lines go right after it, only when milestones are prepared to run in
parallel. The keys stay in English:

```markdown
Depends on: M55
Capabilities: gifts
Resources: device-1
```

`Depends on` is what must be built first, or `none`. `Capabilities` are the parts of the product
it changes: two milestones that share one do not run together, and one without
this line runs alone. `Resources` are things only one can use at a time: a phone,
a port, a migration.

**2. Behaviour.** Scenarios for what depends on a starting state or an order of
actions; a plain `Rules:` list for the rest. Do not dress a simple rule up as a
scenario, and do not state one thing in both.

- A scenario has an ID (`S1`, `S2`), a title, and `Given:`, `When:`, `Then:` lines.
  The three keys stay in English in every language. One `Then:` is one outcome that
  can be observed.
- Between them, cover: what a person gets when all goes well, with real numbers; the
  limits, including exactly at the limit; every refusal, and that nothing changes
  after it; what must *not* happen.
- Write what a person sees, not how the code does it: no classes, tables or files.
  An endpoint or an error code belongs here only when the product *is* an API.
- Each `Then:` and each rule is walked in acceptance as its own item.
- Steps and checks refer to scenarios by ID. The IDs live in the spec, not in code.

| Vague | Checkable |
|---|---|
| Gifting works correctly | Then: Ann has 20, Bob has 40 |
| There is a daily limit | At most 100 a day (UTC); exactly 100 is allowed |
| Errors are handled | A gift to yourself is refused, no balance changes |

A project with [journeys](journeys.md) keeps its scenarios there. List the changed
journey IDs here (`J-2, J-5`) instead of copying them, and keep only the rules no
journey states.

**3. Technical design.** Written after reading the code, not from memory.

- `Now:` how the part being changed works today, with real names.
- `Change:` the solution: which modules, key functions with their signatures, how
  data flows, where the transaction is.
- `Where:` the files expected to change, `(new)` beside a new one.
- `Alternative:` only when it was a real one, and why it lost.
- `Diagrams:` only with a `spec` block in `aikit.yml`: the scenarios drawn or
  changed and the rule-ID range.

Write what is visible outside a module or expensive to undo. Private helpers, local
names and the layout of a class are the builder's. "No change" is a full answer when
the work adds no module, dependency, stored data, public API or departure from the
project's rules; still give `Where:`.

`Change:` and section 4 are approved decisions. `Where:` is a map: the builder may
put the code in another file of the same module and says so in the report.

**4. Contracts and data.** What other code or stored data depends on: endpoints with
their answers and error codes, columns with type, nullability and default, the
migration and what happens to old rows, events, config keys, a new external
dependency.

**5. Risks.** `what goes wrong → what prevents it`. Think of two at once, a repeat, a
failure halfway, old clients and old data, permissions, rolling back, load. Write
only those that apply here. A risk with no answer is a question for the owner.

**6. Checks.** `E2E:` names the tests and the scenarios they cover, or says "none" and
which gate applies instead. `acceptance:` is `yes` when there is something a person can use,
followed by how they use it, in plain words. `no` when there is nothing to walk.

**7. Steps.** Each is one pass of work with its own review. A step says what to
build and may name its scenarios. A rule that appears only in a step is in the wrong
place: the owner approves Behaviour.

## In another language

The word for Behaviour comes from `plan.markers.done_when`, the acceptance line from
`plan.markers.acceptance`. A Russian spec writes `**Продукт**`, `**Поведение**`,
`Правила:`, `**Техническое решение**` (`Сейчас:`, `Меняем:`, `Где:`, `Альтернатива:`,
`Диаграммы:`), `**Контракты и данные**`, `**Риски**`, `**Проверка**`, `приёмка: да`
and `утверждено <дата>`. `Given:`, `When:`, `Then:`, `E2E:` and the scheduling keys
stay as they are.

## Specs written before this format

They stay valid and are not rewritten. Their "Done when" (`Готово, когда`) is
Behaviour, their **Architecture** line is Technical design with Contracts and data.
A project whose `plan.markers.done_when` holds the old words keeps using them as the
name of the Behaviour section until its owner changes the marker.

The `plan` skill (`skills/plan/SKILL.md`) writes specs and holds the full rules.
What happens to a spec before the build: [spec-review.md](spec-review.md).
