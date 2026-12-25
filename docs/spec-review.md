# Spec review — an independent read before the build

<!--
WHAT: the one procedure for reviewing a milestone's spec before code exists. `plan`,
      `spec` and `autopilot` follow it; `/aikit:review spec` runs it by hand.
WHY:  the reviewer in step-loop judges code against the task. When the task
      itself has a hole, it faithfully approves the hole. `bin/spec check` and
      the owner's gate do not close this: the first checks form, the second
      asks one person to notice what is missing.
HOW:  §1 when, §2 the round, §3 what happens to the report, §4 the record.
-->

## 1. When it runs

`review.spec` in `aikit.yml`: `auto` (the default, also when absent) or `off`.

**One milestone per reviewer, and only a milestone about to be built** — the next
one, or those the owner had prepared out of order to run in parallel. Any other
will change before anyone reaches it, so reviewing it now is paid for twice.

| Project | Where the review happens |
|---|---|
| with a `spec` block | `spec` §2: after the draft, before its gate, so the scenarios are reviewed together with the text |
| without one | `plan`: before the spec is presented to the owner |
| without one, when the spec was written long before its turn | `autopilot` A1: again when it opens, if the code it relies on changed |

**Skip it** when the milestone changes nothing a person can observe — a
refactor, a rename, a dependency bump — *and* touches no stored data, public
API, permission or security rule. Say in one line that it was skipped and why.
When in doubt, run it.

**Do not repeat it.** If the record in §4 covers this milestone and neither its
text, nor its scenarios, nor the code it relies on changed since, the review is
done.

## 2. A round

Do the free checks first: with a `spec` block, `bin/spec check --mode draft` is
already green. Never spend the reviewer on what a program can find.

Spawn a **fresh** `spec-reviewer`, its model resolved by [models.md](models.md)
§3 (tier `top`). The brief holds paths, not pasted files:

1. the owner's original request, verbatim, when you have it;
2. the file with the spec and the milestone's ID, the project's rules, and the
   architecture diagram and decisions (`system.c4`, ADRs) when they exist;
3. with a `spec` block, the scenario and journey files this milestone changes;
   With other open specs, their paths too, to check this one against: a shared
   rule, stored data or module, and whether `Depends on` and `Capabilities` say so;
4. the language of the report: `language` from `aikit.yml`, or the spec's own;
5. in round 2 only: the previous report, verbatim, and the diff of the fixes;
6. nothing about why the author thinks the plan is good.

Save the report unedited under the ignored evidence directory, `TaskStop` the
agent, and run the gate:

```bash
"$AIKIT/bin/verdict" review <report> --ledger <evidence>/<milestone>/draft-review.json \
  --round N --cap <review.rounds.spec, default 2>
```

Exit 0 is clean. Exit 1 allows the fix and one more round. Exit 2 stops: the
cap, a repeated finding, or a malformed report. For a malformed one, ask the
same agent once to resend it in the format. A milestone reviewed again after
its text changed starts a new ledger.

## 3. What happens to the report

**Open the code behind each finding before acting on it.** A reviewer can be
confidently wrong, and a spec bent to satisfy a wrong finding is worse.

- **A Critical or High that holds** — whoever wrote the text fixes it: the spec
  in this session, scenarios through a fresh `spec-writer` in draft mode. Make
  the smallest edit that closes the hole. Behaviour — a rule, a limit, a
  refusal, an error a person sees — goes into Behaviour, each rule once; a
  step keeps only the work. A spec that doubles in size under
  review has failed it.
- **One that does not hold** — leave the text and record why. If that was every
  blocking finding, do not run round 2; show the owner both positions.
- **An untrue technical design** (sections 3 and 4) — correct it to what the work needs.
  A wrong path in `Where:` is just fixed. The owner
  has to see it: in a spec already approved, this stops the run as a question.
- **Medium** — fix it when it is one line, otherwise list it.
- **A question** — the owner's. Never answer it yourself, and never turn your
  recommendation into the text before they agree.
- **A fix that would change what a person sees, what is stored, or who may do
  what, beyond the owner's request, or the architecture they would approve,** is
  a question too, whatever the reviewer
  called it.

Round 2 runs only after a Critical or High was fixed.

**Questions stop the run.** Before an owner gate, they are presented at that
gate. In an unattended run, or with `spec.gates.draft: auto`, stop and ask. The
rest of the milestone waits: these questions are about what gets built, so
work done before the answer may be the wrong work. Put the answers into the
spec or the draft, then continue. An answer needs no further review unless it
changes other steps. An answer is behaviour, so it goes into Behaviour too.

**An approved text is not edited silently.** When autopilot opens a milestone
the owner already approved, a fix that only removes a contradiction or makes a
criterion checkable is allowed and listed in the report. In a feature worktree
(`--feature`) the approved text is fixed: any needed edit stops the run.

## 4. The record

`<tracker>/<milestone>/draft-review.md`, in `language`, short:

```markdown
# <milestone> — spec review before the build
Reviewed at: <commit> · Rounds: <n> · Outcome: <clean | stopped, why | skipped, why>

## Fixed
## Rejected, with the reason
## Questions, with the owner's answers
```

Tell the owner the same things in the same order, questions first. Do not paste
the reviewer's report.
