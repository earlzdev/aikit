---
name: acceptance-loop
description: After step-loop, put a finished milestone through acceptance — a separate agent walks the feature by hand on a disposable stand, without the diff, and says whether it is fit for a person. Runs only on a milestone whose plan line says acceptance is required.
---

# acceptance-loop — the second check beside review: is this fit to use?

In Codex, first read [the runtime contract](../../docs/codex-runtime.md).
Its dispatch, model, binary discovery and Git-mode rules replace Claude-specific
operations below. Explicit owner restrictions always take precedence.

<!--
WHAT: the phase between step-loop and merge. Review answers "is the code
      right?". Acceptance answers a different question: "can this be used?"
WHY:  a test suite checks what the author foresaw, which is why the findings
      that matter keep arriving through the owner's own eyes while the suite
      is green. What was missing was never more tests — it was A LAYER OF
      JUDGEMENT.
HOW:  bring up a disposable stand, assemble a BRIEF (no diff!), run the
      `acceptance` agent, put its report through a mechanical gate, and decide
      whether the milestone may merge. Rounds work like step-loop's.
-->

Read `aikit.yml` first: `acceptance` (rounds, model, budget, stand, hands,
truth, browser, entrypoints, seed, tripwire_ignore), `plan.markers`, `tracker`,
`evidence`, `language`, and the optional `plugin_root`.

Resolve the `acceptance` agent's model by [docs/models.md](../../docs/models.md)
§3 (tier `middle` unless the owner moved it; an explicit `acceptance.model` still
wins on Claude) and pass it as the spawn's model. Do not pick one yourself — see
`docs/config.md`.

## When the milestone has approved journeys

Follow [journeys](../../docs/journeys.md) on every round. Generate the walk
after startup and before dispatch. Include the walk JSON as part of the owner
scenario, preserving the original checklist and exploratory probes. Supply
--journeys SPEC on every verdict gate, including --write, and pass the same
tripwire exclusions at walk creation. Preserve the final evidence until
promotion. A missing setup blocks the walk. Never accept a simulated pass.

## Finding aikit's own binaries

```bash
# aikit's binaries live in the INSTALLED PLUGIN, not in this project. Resolve
# them once, in this order — `$CLAUDE_PLUGIN_ROOT` is set in some contexts and
# NOT in a Bash tool call, so it can never be the only source.
AIKIT="$(plugin_root_from_aikit_yml)"                                    # `plugin_root:` in aikit.yml, if set
AIKIT="${AIKIT:-$CLAUDE_PLUGIN_ROOT}"                       # the variable, when present
AIKIT="${AIKIT:-$(ls -d ~/.claude/plugins/cache/aikit/*/*/ 2>/dev/null | sort -V | tail -1)}"
AIKIT="${AIKIT%/}"
"$AIKIT/bin/verdict" --help >/dev/null || echo "aikit binaries not found — set plugin_root: in aikit.yml"
```

`plugin_root_from_aikit_yml` above is shorthand: read the optional top-level `plugin_root:`
key out of `aikit.yml` yourself. It is the directory holding `bin/`, not
`bin/` itself. Set it when the plugin lives somewhere the glob does not reach.

## When this phase exists, and when it does not

**Only when the milestone's plan entry says so** — the line matched by
`plan.markers.acceptance` in the milestone, and nothing else.

- acceptance **yes** → the phase is MANDATORY. It cannot be skipped. A stand
  that did not come up, a spent budget, an agent that did not get there — all
  of those are "could not", not "good", and the merge waits.
- acceptance **no** → there is no phase, and that is the owner's deliberate
  answer rather than a forgotten line: a milestone with no interface has
  nothing to click, and a stand plus a live model costs money.
- **the line is missing entirely** → do not assign the phase yourself and do
  not decide on the owner's behalf. Say the line is missing and ask.

Beside that line the owner writes a **scenario in words**. Without one the
acceptance agent wanders: the checklist says what should exist, the scenario
says how the thing is used. No scenario — ask, do not invent one.

## Inputs, stated by whoever invokes this skill

- **Milestone** — its number, title, **Product** and **Behaviour**, verbatim.
  Nothing from Technical design, Contracts and data, Risks, `E2E:` or the steps:
  they name files, tables and functions. For an older spec: its reasoning and
  "Done when", without the Architecture, diagrams and E2E lines or the steps.
- **Checklist** — one item per `Then:` line, its text verbatim after the
  scenario's ID (`S1: Ann has 20, Bob has 40`), and one per line under `Rules:`,
  verbatim. In an older spec, one per "Done when" line.
- **The owner's scenario** — in words, from the milestone.
- **Round cap** — `acceptance.rounds`, default 3.
- **Screens to capture** — optional; the spec sync's list, when the project
  keeps diagrams (the `spec` skill, §4).

## What the acceptance agent does NOT get — the skill's central rule

No diff. No list of changed files. No account of how it was built. No module,
endpoint or component names.

The author knows where to click and steps over the rakes without noticing. An
agent holding the diff reproduces exactly that blindness: it checks what the
code says rather than what a person needs — becoming a second code review,
which the project already has.

**The brief is exactly four things**, and nothing beyond them (the agent is
stateless; the whole context is handed over on every run):

1. the milestone's Product and Behaviour, as cut above — "why" is what separates an
   unfinished thing from a deliberate decision; without it, a capability that
   is absent *on purpose* gets filed as a bug;
2. the checklist;
3. the owner's scenario, in words;
4. the hands and the truth source — from `acceptance.hands` and
   `acceptance.truth`, whether those are commands, MCP tools or a skill —
   plus `acceptance.entrypoints`, `acceptance.seed`, the output language, and
   **the evidence root** from `evidence`, with **no project file names**. The
   root is a directory the run writes to, not a fact about the code, so it
   costs the no-diff rule nothing — and without it the agent captures where the
   gate does not look, which fails a blameless run.

**Screens to capture**, when the invoker passes the spec sync's list: add it to
item 4 as "also capture these screens, saved under exactly these names" — each
line a file name and the screen as a person names it. It names screens, not
code, so it costs the no-diff rule nothing; reread it as a stranger would all
the same, and cut any line that names a component or a module.

Nothing in the project is forbidden to the agent; item 4 tells it which tools
reach THIS product, so it does not spend a budget discovering that. Its
blindness to the implementation is not its tool list — a shell alone would
defeat that — it is this brief plus a gate that accepts only evidence the
product produced.

While assembling the brief, reread it as a stranger would. If it lets anyone
work out WHAT WAS CHANGED IN THE CODE, cut that out.

## Phase 0 — the stand

Run `acceptance.stand.up` — a command, or the tool sequence it names. It must bring up a **disposable** stand and seed
whatever `acceptance.seed` describes — empty, deliberately: acceptance walks
the path from zero, like an owner with a new account, not through yesterday's
data where everything is already set up.

**Production, never.** If the stand does not come up, that is "could not":
report it and stop. Do not proceed to merge.

## Phase 1 — round N of the cap

**Close the previous round's agent before touching its captures.** From round 2
on, call `TaskStop` with the last round's acceptance agent id. `is not running
(status: completed)` is the normal answer and costs nothing. The agent still
running is the one this is for: it can drop a capture into
`<evidence>/<milestone>/` after the archive below has run, where this round's
gate will take it, and every file it writes moves the tree under this round's
tripwire and voids a run that did nothing wrong. Then drop the id — the new
round gets a fresh agent, never that one.

**Then put the previous round's captures out of reach.** From round 2 on,
everything round 1 wrote is still sitting in `<evidence>/<milestone>/`, and the
gate accepts any capture it finds there. A round that took no actions at all
can pass by citing the previous round's screenshots — and rounds 2 and 3 exist
precisely *because* round 1 blocked, so this lands on exactly the runs that
matter. Archive them:

```sh
# Before every round, including the first: a stopped run leaves captures too.
# POSIX sh on purpose — `compgen` is a bash builtin and this block is run by
# whatever shell the orchestrator has, which on macOS is zsh. A bash-ism here
# fails silently: the guard goes false, nothing is archived, and the hole this
# closes is quietly open again. No test in this project can catch that.
prev="<evidence>/<milestone>"
archive="$prev/round-$((N-1))"
mkdir -p "$archive"
find "$prev" -maxdepth 1 -type f -exec mv -n {} "$archive/" ';'
rmdir "$archive" 2>/dev/null || true      # nothing to archive; leave no empties
```

`mv -n` never overwrites: re-entering a round — a respawn, a restarted stand —
must not replace round 1's captures with round 2's. Archived, not deleted: the
screenshots are the human's record of what happened, and the gate only ever
looks at plain files directly inside `<evidence>/<milestone>/`, so a
subdirectory is invisible to it. The agent writes a fresh `verdict.json`
itself, so nothing it needs is lost.

**Fingerprint the working tree before you spawn anything:**

```
"$AIKIT/bin/verdict" tree [--tree-ignore <glob>]…   # record this digest
```

Pass `acceptance.tripwire_ignore` from `aikit.yml` as `--tree-ignore`. Using a
product mutates a repository — bytecode, build output, logs — and a run that
edited nothing must not be called void because the test suite wrote a `.pyc`.
Anything git already ignores never counts; this is for generated files a
project happens to track. `verdict tree --show` lists what is currently dirty
if you need to work out what to exclude.

The acceptance agent can edit this project — a shell alone is enough for that.
"You only report, someone else fixes" is an instruction it could talk itself
out of on a long run, so Phase 2 hands this digest back to the gate, which blocks
if the tree moved while the run was happening. A run that edited the code it
was judging is void, not passed.

Announce it: "Acceptance, round N of `<cap>`." Spawn the `acceptance` agent
(Agent tool) with the four-part brief, the round number, and the budget from
`acceptance.budget` (`--max-actions`, `--minutes`).

`acceptance.hands` and `acceptance.truth` are what stop it hunting for a way in:
the agent has every tool the project has, and without the brief it would spend
budget working out which of them reach this product.

*(A note for whoever tries to make this cheaper: the agent's inherited tool
schemas are a real per-turn cost, and there is currently no way to trim them.
`tools:` in an agent's frontmatter is static, while `hands` and `truth` are
per-project — a fixed list cannot name the MCP tools the Android path depends
on — and the spawn itself takes no tool list. Do not write an instruction that
says otherwise; 0.4.0 shipped one for three review rounds before anyone noticed
it could not be followed.)*

There are three spend limits and they are not a suggestion: whatever cap the
stand's seed applies, the action count, and the run timeout (both enforced
inside the driver). Hitting one produces "got this far, and why" in the report
instead of a run that silently trails off.

For round ≥ 2 add ONE line to the brief: "the previous round found these,
check them again" — with the findings, and **no account of how they were
fixed**. Whatever the agent confirms is fixed comes back in the report's
`verified_fixed` list rather than as a finding; a round that reports only
`verified_fixed` and no blockers is the loop converging.

## Phase 2 — the gate

```
"$AIKIT/bin/verdict" gate <milestone> \
  --tracker <tracker> --evidence-root <evidence> --lang <language> \
  --expect-tree <the digest from Phase 1> \
  --tree-ignore <glob>…          # THE SAME globs Phase 1 used
```

**The `--tree-ignore` globs must match Phase 1's exactly.** The gate does not
remember them: it recomputes the digest from scratch, so a Phase 1 that ignored
`*.pyc` and a Phase 2 that did not are comparing two fingerprints built by
different rules, and they differ even when nothing moved. That reports "the
working tree changed during the acceptance run" on a run that changed nothing —
the same `.pyc` failure `tripwire_ignore` was added to prevent, one level up.

The gate is mechanical and returns non-zero in three cases:

- there is a finding of class **broken** or **lies**;
- **the report is defective**: no "what I could not check" line, one of the
  five probes unanswered, a checklist item marked passed with no evidence, a
  checklist item that did not pass at all, evidence on a passed item that is
  neither `screen:` nor `db:`, a `db:` with nothing after it, a `screen:` that
  is not one plain capture filename, or a `screen:` naming a file that is not
  in `<evidence>/<milestone>/` — a capture that is not on disk did not happen;
- **the working tree moved during the run** — or could not be fingerprinted at
  all, which fails closed for the same reason a stand that did not come up is
  "could not" and never "good". The defect names the paths that moved, so a
  block is always actionable: either the agent edited what it was judging, or
  a generated file belongs in `tripwire_ignore`.

None of the three can be lifted by an owner override except a finding: an
incomplete run and a void run are not opinions to disagree with.

A defective report blocks exactly like a breakage, deliberately: an acceptance
run that never looked at the data has not earned the right to say "good". When
the gate objects to the report, that is **not** a reason to edit the report by
hand. Hand the agent its own output back and ask it to complete it.

Class **clumsy** does not hold the merge — it goes to the owner as a line.

## Phase 3 — fixing, and the round decision

**The acceptance agent only reports; someone else fixes.** Same separation of
roles as step-loop — and, as there, the fixing is not yours to do by hand. The
milestone's code is finished by the time acceptance runs, so no implementer is
still holding it: send each blocking finding into a **fresh `step-loop`** as
the task, delegated, with `review.rounds.fix` as the cap and this milestone's
`<tracker>/<milestone>/step-notes.md` — a fix is a step like any other, and
its implementer is as fresh as the rest. A fix arriving after
acceptance deserves a review round of its own, and dispatching it keeps the
orchestrator out of the diff exactly as §2 of `autopilot` requires.

For a spec-enabled project, restore the freeze before these repairs, pass
the guards, token, approved cases and deviations path through step-loop, then
repeat spec sync and final validation after each repair. Refresh capture
requests and run the entire acceptance round on the new build. Do not edit
approved expectations to match a failed walk.

After each fix:

1. re-run the affected zone's `verify` command from `aikit.yml`;
2. **run acceptance again, WHOLE** — not "just recheck that point". A fix
   breaks its neighbour, and an acceptance that only revisits what was fixed
   cannot see that by construction;
3. a new round means a FRESH instance of the agent.

Decision:

- gate returned 0 → Phase 4, acceptance passed;
- otherwise → a new round, until the cap is spent;
- **cap spent** → stop, `TaskStop` the last round's agent as Phase 1 does, keep
  every fix, report to the owner with what remains open. Do not merge.

If you disagree with a finding, do not edit the code and do not drop the
finding silently. Leave it, and put both positions to the owner. **Only the
owner lifts a block**, and lifting is written as a line in
`<tracker>/<milestone>/acceptance-override.md`:

```
- lifted by owner: <the finding's text, verbatim> — <reason>
```

The gate reads that file itself. The record is required not as ceremony: it is
the only way to see how often the acceptance agent is wrong.

## Phase 4 — close out

`TaskStop` the last round's acceptance agent first, as Phase 1 does between
rounds: a verdict written while it is still running is checked against a tree
and an evidence directory that are still moving.

```
"$AIKIT/bin/verdict" gate <milestone> --write ...   # same flags as Phase 2,
                                                    # --tree-ignore included
                                # → <tracker>/<milestone>/acceptance-verdict.md
<acceptance.stand.down>                                          # the stand is disposable
```

Only the verdict and the findings, as text, are committed to the milestone's
tracker. Screenshots and tree dumps stay in `<evidence>/<milestone>/` on the
machine and out of git — otherwise the repository swells with pictures and the
history holds nothing readable.

To the owner, in `language`: the verdict, findings by class, the "what I could
not check" line, the run's spend, and the number of rounds — and, when screens
were asked for, which of them are in `<evidence>/<milestone>/` and which are
missing. Copying them into the spec is the close-out's job (`autopilot` D), not
this skill's: it is a commit, and this phase commits nothing but the verdict.

## Keeping score afterwards

Deliberately seeding breakages as regular calibration is **rejected**: "said
ok, then said not-ok once something was broken" proves only that the agent is
not blind, while what actually harms us is leniency. Measure differently:
**every finding the owner makes after a green acceptance is written as a line
in `<tracker>/<milestone>/acceptance.md`** — "acceptance missed this". That
file is yours and nothing overwrites it; the gate writes its own verdict beside
it, in `acceptance-verdict.md`. Three or
four such lines in a row is the signal to fix this instruction, or to move the
role up a tier (`models.roles.acceptance: top`), which is the cheapest lever
available. Seeded breakage stays a
one-off tool for a specific occasion — when the score has gone bad and it is
unclear whether the agent got dull or the instruction is poor.
