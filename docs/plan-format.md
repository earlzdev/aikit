# The plan and a milestone's spec, by example

The **plan** is the long-term list of milestones. The **spec** of a milestone
says how it behaves, how it is arranged and in which steps it is built. The spec
is written when the milestone is next, reviewed ([spec-review.md](spec-review.md)),
and approved by the owner before the build.

The full specification is the `plan` skill (`skills/plan/SKILL.md`). This is
one screen of what it produces, so a reader can see the shape before reading
the rules.

Milestones are numbered `M<n>` — **M for milestone** — and their steps carry
the milestone's number with a suffix: `M57.1`, `M57.2`. The prefix is a
convention, not something aikit parses (`plan.markers.milestone` matches the
status glyph, not the number), but keeping it makes a milestone identifiable
in a commit message, a tracker directory name and a `verdict gate` argument
without any surrounding context.

Milestones are `##`, steps are `###`. Steps go through step-loop; the whole
milestone goes through acceptance-loop. State lives in the heading: `→`
planned, `✅` done with a date.

```markdown
# Plan

## General rules for every milestone below
- Migrations are mandatory; a model change ships with its revision.
- No milestone leaves the suite red.

---

## ✅ M56 — Acceptance by agent: a phase of its own after review · done 2026-09-07

The review loop answers "is the code right?". Nothing answered "can a person
use this?" — which is why every finding that mattered in the first week of
September arrived through the owner's own eyes while the suite was green. What
was missing was not tests. It was a layer of judgement.

### M56.1 — The disposable stand and the read-only role
### M56.2 — The driver: accessibility tree, screenshots, budgets
### M56.3 — The gate: an incomplete report blocks like a breakage

**E2E:** `test_acceptance_gate.py`, existing suite stays green.

**Done when** a milestone marked for acceptance cannot merge until a separate
agent has walked it and its report has passed the gate.

acceptance: no

---

## → M57 — A new client's file carries its card data · planned 2026-09-07 · approved 2026-09-08

Today the card is filled in by hand after the file is uploaded, and the two
drift apart within a day. The file becomes the source of truth for both.
Files uploaded before this stay as they are: nobody asked to convert them.

**Done when**
- You upload one file and the client's card shows what the file says, with
  nothing typed twice.
- A field changed in the form is in the file the next time it is downloaded.
- A file with a broken card block is refused with the line that is wrong, and
  the client's card does not change.

acceptance: yes
Upload a file for a brand-new client, open the card, change one field in the
web form, save, then download the file again and check the change is in it.

**Architecture:** the card is stored only in the file; the `cards` table goes.
Two copies are what drifted apart. Alternative: sync both ways, which keeps the
second copy.

**E2E:** `test_client_file_card_e2e.py`

### M57.1 — The parser accepts the card block
### M57.2 — The web form writes it back on save
```

**One file per milestone.** With `plan.milestones` set in `aikit.yml`, the
same milestone sections live in `<plan.milestones>/M57.md`, and `PLAN.md` is an
index — general rules, then one line per milestone with its status glyph and a
link; closed milestones move to `done/`. The `plan` skill, §0. A milestone
without a link has no spec yet. With a `spec` block, a spec also carries a
`**Diagrams:**` line naming the scenarios it draws — see `docs/spec-format.md`.

A project writing its plan in another language uses its own words and records
them in `plan.markers` — that config is what tells every skill where the "done
when" block and the acceptance line are.
