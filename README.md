# aikit

A delivery pipeline for [Claude Code](https://claude.com/claude-code), with a
local Codex CLI adapter, that can
run without someone watching it.

Keep a long-term plan of milestones. Write a spec for the next one, and have it
reviewed **before any code exists**. Take each step through a reviewer that
**cannot edit code**. Take each finished milestone through an acceptance agent
that **never sees the diff**. Nothing passes on the author's own word.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/steploop-dark.gif">
  <img alt="A two-milestone plan running: the plan on the left ticking off step by step, the whole pipeline as a graph in the middle with the live block lit, and on the right the implementer and reviewer during a step, then the stand and the owner's scenario during acceptance." src="docs/steploop-light.gif" width="900">
</picture>

A real two-milestone run. The plan is on the left and its steps tick off one at
a time; the middle is the pipeline itself, every block on screen throughout,
with the live one lit; the right is whatever is happening inside that block.
Round one of `M1.2` comes back blocking, on purpose — the loop is the product,
and a clean straight-through run would show you the opposite of what this does.
[**Watch the pipeline interactively →**](https://claude.ai/code/artifact/00501ab2-7b5e-470b-b5bf-8a71054e279c)

## Why it exists

A test suite checks what the author foresaw. That is a real limit, not a
staffing problem — which is why the findings that matter keep arriving through
the owner's own eyes while the suite is green. Adding more tests does not fix
it. What is missing is a **layer of judgement**: someone who uses the thing and
says whether a person could.

aikit adds three such layers, and they work the same way — by taking something
away rather than by asking nicely:

| | how it is independent |
|---|---|
| `spec-reviewer` | did not write the spec and cannot edit it — it reads it beside the code, looking for what it leaves out |
| `reviewer` | has no `Write` or `Edit` tool at all — it *cannot* patch what it reviews |
| `acceptance` | its brief contains no file names — looking for the code destroys the only check it exists for |
| the gate (`bin/verdict`) | a program, not a paragraph: an incomplete report exits non-zero exactly like a breakage |

A rule enforced by an instruction holds until the first long run. A rule
enforced by a missing tool holds always.

## Install

```
/plugin marketplace add earlzdev/aikit
/plugin install aikit
```

**Then restart Claude Code.** Skills and agent types are read at startup, so
until you do, `/aikit:init` is not there and neither are the agents — which
looks exactly like a failed install and is not one. The same applies to
upgrades: `/plugin marketplace update aikit && /plugin install aikit` puts the
new version in the cache, and the session you are sitting in keeps running the
old one until it restarts.

To upgrade later, and to check which version you are actually on:

```
/plugin marketplace update aikit
/plugin install aikit
ls -d ~/.claude/plugins/cache/aikit/*/*/ | sort -V | tail -1
```

That last line is the path the skills themselves resolve to. Several versions
stay cached side by side and the glob takes the highest it finds, so it is
worth looking rather than assuming.

Then, in a project:

```
/aikit:init
```

It reads the repo, asks only what it cannot infer, writes one `aikit.yml`, and
**proves the pieces run** rather than declaring success.

## Use

### Codex (local adapter)

Build a self-contained Codex plugin from the same skills and role procedures:

```sh
python3 bin/codex-kit build --output out/codex-local
```

The plugin is `out/codex-local/aikit`; its local marketplace lives under
`out/codex-local/.agents/plugins/`. To install it in your Codex environment:

```sh
codex plugin marketplace add ./out/codex-local
codex plugin add aikit@aikit-local
```

These install commands change your Codex configuration; building alone does
not. Start a new Codex session and invoke aikit's installed `init`, `plan`,
`step-loop`, `acceptance-loop`, `autopilot`, or `security-audit` skill by name.
The same `aikit.yml`, gates, evidence formats and stand commands are reused.

The CLI adapter defaults to **local work without staging, commits or pushes**.
It uses file snapshots for per-step review, fresh sessions for reviewers and
acceptance, and a held CLI session for implementer fixes. Reviewer source
access is read-only, including shell commands; scratch output is permitted.
Orchestrated runs dispatch through a project-bound local MCP role broker to
avoid nesting Codex OS sandboxes; standalone role calls can use the CLI runner.
See [the runtime contract](docs/codex-runtime.md) for commands and limitations.
Current support covers local CLI with command-based hands. Real dummy-project
tests exercised setup, planning, broker-driven autopilot, a blocking review and
held-builder repair, blind CLI acceptance, and security proof/refutation.
Browser acceptance, external product MCP hands, scanners and cloud/desktop
execution are not yet validated by these fixtures.

Checks, including a disposable installation and real sandbox probe without
model calls:

```sh
python3 -m unittest discover -s tests
python3 tests/codex_smoke.py
```

Use a fresh build output directory for each rebuild; the builder never deletes
an existing distribution. No generated workflow needs manual maintenance.

### Claude Code

```
/aikit:plan  <what to build>     # the plan, and a reviewed spec of the next milestone
/aikit:autopilot                 # run the pipeline until done or genuinely blocked
```

or a single piece on its own — each skill is invocable by name:

```
/aikit:step-loop <task>          # build it, then loop an independent reviewer
/aikit:acceptance-loop <n>       # walk a finished milestone by hand
/aikit:spec check                # are the diagrams still true to the code?
```

or a review alone, in any repository, with or without `aikit.yml`. It commits
nothing and leaves no aikit files behind:

```
/aikit:review spec [file]        # holes in a spec or plan, before the build
/aikit:review code [base]        # a finished change against its task, checks included
```

## A plan, and a spec for each milestone

```
spec/
├── PLAN.md                 the plan: one line per milestone, in order
├── milestones/
│   ├── M3.md               the spec of the milestone that is next
│   └── done/               closed ones, never rewritten
└── tracker/                what the agents record as they work
```

A milestone gets its spec when its turn comes, or earlier if you ask. The
spec is what you approve, in this order:

1. **Product** — why, and what is left out;
2. **Behaviour** — Given/When/Then scenarios, plus the limits and refusals;
3. **Technical design** — how it works now, what changes, in which files;
4. **Contracts and data** — API, schema, migrations, when they change;
5. **Risks** — what can break and what prevents it, when there is something;
6. **Checks** — end-to-end tests, and whether a person's walk is needed;
7. the steps.

How it goes:

1. `/aikit:plan` writes the plan and the next spec.
2. A `spec-reviewer` reads the spec beside the code it will change: missing
   cases, contradictions, loopholes, a technical design that does not match the code.
   What only you can decide comes back as a question.
3. You answer and approve.
4. `/aikit:autopilot` builds it step by step. A builder that meets something the
   spec does not settle stops and asks. A reviewer checks every step.
5. Acceptance walks the result, when the spec says so, and the milestone closes.
6. The next milestone with an approved spec starts. Without one, autopilot
   writes it, has it reviewed, and waits for you.

What goes into a spec, with an example: [`docs/spec-format.md`](docs/spec-format.md).
The plan: [`docs/plan-format.md`](docs/plan-format.md). The review:
[`docs/spec-review.md`](docs/spec-review.md).

## Understand a feature and try it

Open the [example behavior index](docs/examples/behavior/README.md).
With [journeys](docs/journeys.md) enabled, the same short Given/When/Then
cases drive change review and independent acceptance walks. A new case starts
as **Not run**. Each expected outcome needs a capture from the tested build.

## Choose checks by risk

Enable [adaptive execution](docs/adaptive.md) to classify a step before work
and verify the actual change against the project's check registry. A typo can
stay on targeted checks. A one-line permission change triggers full verification.
The [Python controller](docs/controller.md) reads numbered steps directly
from the approved spec, dispatches roles, limits retries and gates handoff.
Use `/aikit:stats M12` to see role time, token usage and check reuse.

## Work on independent milestones

```
/aikit:plan M12 M13 M15          # prepare and review these specs, out of order
/aikit:worktree M12              # open or resume a manual feature
/aikit:autopilot --parallel 3    # schedule up to three independent workers
```

Only a milestone whose spec you approved can start; a program checks the mark.
Both use the [same plan](docs/worktrees.md). Manual claims stay separate.
Each worker stops before integration. Review and walk the combined product
in a separate checkout before merging. Existing autopilot stays sequential.

## Work tickets in shared repositories

```
/aikit:ticket KEY-123            # spec → review → your yes → build → acceptance
```

For code that is not yours alone. The spec, notes and evidence stay in a private
task folder, one ticket may change several repositories, and a program checks
that nothing of aikit got into their code or commits.
[How to set it up](docs/ticket-mode.md).

## Read diagrams, not code

Optional, chosen at `/aikit:init`; the `spec` block in `aikit.yml` turns it on.
Each milestone's scenarios are drawn as
[LikeC4](https://likec4.dev) dynamic views **before** the code: every step,
and every case — no network, a double tap, no rights, a limit — as its own
branch, with the rule it follows (`BT-4`) or a red open question (`❓ Q-3`) where
nobody has decided yet. You approve the drawing; then it is **frozen** while
the milestone is built. Both runtimes check frozen contents and the Claude
hook also denies edits through matched editing tools. Builders report where the
code had to differ instead of redrawing it. After the last step, one
`spec-writer` reconciles the diagrams with the code, and `bin/spec check` has to
pass:

- every endpoint a scenario names is in the API contract (generated from the
  code, or written first);
- every rule a scenario cites has a test with that ID in its name — the test
  names are the rules, there is no prose rules file to drift;
- every container's `metadata { path }` exists, and LikeC4 validates.

You then read the final diagrams against the draft, with a reason for every
difference. Everything lives in `spec/`: the plan, the milestones' specs, the diagrams, the contract, the decisions, the tracker.
Format and example: [`docs/diagrams-format.md`](docs/diagrams-format.md).

## One config, not copied templates

Everything project-specific lives in one `aikit.yml` at the repo root, read at
**runtime**:

```yaml
zones:
  - key: backend
    paths: ["src/**"]
    verify: "pytest -q"
verify_all: "ruff check . && pytest -q"
review:
  spec: auto                     # review each spec before the build; or off
  rounds: { develop: 3, fix: 2 }
```

This is the design decision the whole plugin turns on. aikit's predecessor
substituted values into copied template files at scaffold time — which works
exactly once. Two projects built that way ended up five versions behind with no
upgrade path, because a rendered copy can only ever be re-rendered over the
owner's own edits. Reading the values at runtime means upgrading aikit changes
nothing in the project.

Full reference: [`docs/config.md`](docs/config.md). Worked examples:
[`docs/examples/`](docs/examples/).

Each spawned role runs on a **tier**, not a named model: both reviewers,
spec-writer and security hunter on `top`, the builder, acceptance and refuter on
`middle`. Claude Code maps the tiers to `opus` / `sonnet` / `haiku`; in Codex
you name the model (and reasoning effort) behind each tier once. Table and
overrides: [`docs/models.md`](docs/models.md).

## The agents and their lifetimes

Autopilot dispatches; it does not build. Every line of code in a run is written
by an **implementer** and judged by a **reviewer** that has no editing tool,
and each agent lives exactly as long as its authorship does:

| | lifetime | why |
|---|---|---|
| `spec-reviewer` | fresh every round | it must not have written the spec, nor be anchored to its own first reading |
| `implementer` | fresh per step, **held** across that step's review rounds | the agent that wrote the code knows why it chose what it chose; a new one re-deriving that from a diff is worse and costs more |
| `reviewer` | **fresh every round** | a reviewer that blessed something in round one is anchored to bless it again. Its cold start is identical on every spawn and therefore cached — carrying its transcript over would cost more, not less |
| `acceptance` | fresh every round | same reason, plus it must never learn how the thing was built |
| `spec-writer` | fresh per draft, fresh for the sync | the draft and the sync answer different questions — what should happen, and what the code does — and the sync must not be anchored to the draft it is checking |

No agent outlives its unit. When a step or an acceptance round closes, the loop
calls `TaskStop` on every agent it spawned for it, so nothing still running can
commit into the next step's diff or drop a capture into the next round's
evidence. What it cannot do is take a *finished* agent off the list — no tool
the orchestrator holds does that, and `TaskStop` refuses a completed subagent —
but a finished agent costs nothing while it is still listed.

That split is also what keeps a long run affordable. A conversation re-sends
everything it holds on every turn, so one agent building twenty steps ends up
paying for the whole plan on the last one. Twenty short-lived implementers do
the same work with the cost bounded by a step; autopilot itself sees only
summaries, reviewer reports and verdict lines — and never a diff or a file's
contents.

## What ships

```
skills/     init · plan · spec · review · worktree · step-loop · acceptance-loop · autopilot · ticket · stats · security-audit
agents/     spec-reviewer · implementer · reviewer · acceptance · spec-writer · security-*
bin/        verdict (the gate) · drive (browser hands) · probe · spec (the spec check and freeze) · ticket
hooks/      the spec freeze — denies edits to approved diagrams during a build
docs/       pipeline*.html · steploop*.html — the two animations, regenerable
```

`bin/verdict` and `bin/spec` are dependency-free Python and unit-tested — they
decide whether a milestone may merge and whether its diagrams are true, so they
are the pieces that have to be right:

```
python3 -m unittest discover -s tests
```

## What your project supplies

Two commands, and only if you want the acceptance phase at all. Leave the
`acceptance` block out of `aikit.yml` and the phase does not exist — the right
configuration for anything with no interface to walk.

- **a disposable stand** (`up` / `down`) — never production, torn down with its
  volumes;
- **a read-only query** — one `SELECT`, under a database role with no write
  privilege. Read-only as a property of the role, not as an instruction: an
  agent that *can* fix the stand to match its expectation eventually will.

Contract and worked example: [`docs/harness.md`](docs/harness.md).

Hands are optional — `bin/drive` attaches to a Chromium over CDP and gives the
agent an accessibility tree plus a screenshot after each action, enforcing the
action and time budgets itself. Point `acceptance.hands` at your own driver when
the browser is only reachable from inside a container — or at MCP tools, for a
stack that is not a browser at all. The agent holds every tool the project has;
`hands` and `truth` only tell it which ones reach this product.

## Licence

MIT.
