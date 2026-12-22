# The plan: what goes into `PLAN.md`

The plan is the long-term list of milestones: what gets built, and in what
order. One line per milestone, readable in a minute. How a milestone behaves is
not here but in its spec, `M<n>.md`: [spec-format.md](spec-format.md).

```markdown
# Plan

## General rules for every milestone below
- A model change ships with its migration.
- No milestone leaves the suite red.

## Open
- → M57 — A user gifts points to a friend · [M57](milestones/M57.md)
- → M58 — A person sees a weekly report of their gifts
- → M59 — Loyalty levels have names

## Done
- ✅ M56 — Points survive a reinstall · 2026-09-07 · [M56](milestones/done/M56.md)
```

- `→` is planned, `✅` is done, with the date.
- **A line without a link has no spec yet.** The spec is written when the
  milestone is next, or earlier when you ask (`/aikit:plan M58 M59`), and the link
  is added then.
- The title says what a person gets.
- The general rules apply to every spec, so no spec repeats them.
- When a milestone closes, its line moves under "Done" and its file to `done/`.

Milestones are numbered `M<n>`, M for milestone, and their steps `M57.1`,
`M57.2`. The number makes a milestone recognisable in a commit message, a
tracker directory or a command.

**A project with one file.** Without `plan.milestones` in `aikit.yml` there are
no `M<n>.md` files: each spec is a `##` section of the plan file, in the same
shape.
