# `aikit.yml` — the project's answers

<!--
WHAT: The one file aikit reads. Every skill, both agents and both binaries
      take their project-specific values from here.
WHY:  the predecessor of this plugin substituted
      values into copied template files at scaffold time. That works exactly
      once. Two projects rendered from it sat five kit versions behind with
      no upgrade path, because a rendered copy can only be re-rendered over
      the owner's local edits. Reading values at RUNTIME means the method can
      ship a new version and change nothing in the project.
HOW:  drop this file at the repo root. `/aikit:init` writes a first draft by
      interview; after that it is hand-edited like any other config.
-->

One file at the repo root. Nothing else in the project is aikit's to own.

```yaml
version: 1

# Language the owner is addressed in. Model-facing instructions are always
# English (a model reads English instructions fine whatever the conversation
# language); this key controls only what is written FOR THE HUMAN — verdict
# text, reports, tracker entries.
language: ru            # ru | en

plan:
  # The long-term plan: the list of milestones.
  path: spec/PLAN.md
  # Optional. Where each milestone's spec lives: PLAN.md stays a list, and each
  # milestone gets its own file here (`M3.md`; closed ones under `done/`). Omit it and every
  # milestone is a section of `path`. See the `plan` skill, §0.
  milestones: spec/milestones
  # The plan is prose a human reads, so its section markers are words, and
  # words differ per project. aikit never hardcodes them.
  markers:
    # A milestone heading carries its STATUS. That glyph is what separates a
    # milestone from a step and from a plain `##` section like "General rules"
    # — `^##+\s` matched all three, which cost the distinction the whole plan
    # format rests on.
    milestone: "^## [→✅]"
    step: "^### "
    done_when: "Поведение"     # the name of the Behaviour section
    acceptance: "приёмка"
    # Quoted KEYS on purpose: under YAML 1.1 — which PyYAML still speaks —
    # bare `yes:` and `no:` parse as the booleans true and false, so the two
    # keys vanish and the marker lookup silently finds nothing.
    "yes": "да"
    "no": "нет"

# Optional. Where the INSTALLED PLUGIN lives — the directory holding `bin/`,
# not `bin/` itself. Set it when the plugin is somewhere the cache glob does
# not reach, or when several versions are cached and the glob picks the wrong
# one. `/aikit:init` prints the version it resolved so you can tell.
# plugin_root: /Users/you/.claude/plugins/cache/aikit/aikit/0.4.0

tracker: spec/tracker   # per-milestone artefacts, committed
evidence: .acceptance   # screenshots and dumps, NOT committed (gitignore it)

# How this project proves itself. One entry per zone; a zone is a path set
# with its own verify command and rulebook.
zones:
  - key: backend
    label: Backend
    paths: ["modules/**", "core/**"]
    rulebook: .claude/projects/01-backend-rulebook.md
    verify: "uv run pytest -q"
  - key: web
    label: Web
    paths: ["admin/**"]
    rulebook: .claude/projects/04-web-rulebook.md
    verify: "npm --prefix admin test"

# Run when a change touches more than one zone.
verify_all: "uv run ruff check . && uv run mypy && uv run pytest -q"

review:
  # Independent review of a milestone's spec BEFORE it is built: auto | off.
  # See docs/spec-review.md.
  spec: auto
  # Which persona reviews. `reviewer` is the one aikit ships; name a
  # project persona instead if the project has zone reviewers of its own.
  reviewer: reviewer
  # Older per-role Claude model keys, still honoured and still winning over
  # the tier on Claude. New projects use the `models` block below instead.
  # Shown commented out because absent and empty are NOT the same:
  # `reviewer:` with nothing after it is a null, not an omission.
  # model:
  #   implementer: sonnet
  #   reviewer: opus
  rounds:
    develop: 3          # cap for a normal implementation step
    fix: 2              # cap for a fix or refactor
    spec: 2             # cap for the review of a spec, before the build

acceptance:
  rounds: 3
  # model: sonnet       # older per-role key, as above — prefer `models`
  budget:
    actions: 120
    minutes: 45
  # The two commands aikit cannot write for you — see docs/harness.md.
  stand:
    up: "scripts/acceptance/stand.sh up"
    down: "scripts/acceptance/stand.sh down"
  # Hands and truth source. `kind` says how the agent reaches them:
  #   command — a shell command it runs
  #   mcp     — tools from an MCP server it already has
  #   skill   — a skill it invokes
  # The agent has EVERY tool the project has; these keys tell it which ones are
  # the hands for this product, so it does not spend budget guessing.
  hands:
    kind: command
    use: "scripts/acceptance/drive.py"   # omit to use aikit's own bin/drive
  truth:
    kind: command
    use: "scripts/acceptance/query.py"   # one read-only SELECT
  browser:
    mode: cdp                       # cdp | local | project
    cdp: "http://127.0.0.1:9222"
  # What the acceptance agent is told it can reach. Names and addresses ONLY
  # — never a file path, never a module name (see docs/harness.md, "the brief
  # is the lock").
  entrypoints:
    - name: "Landing"
      url: "http://localhost/"
    - name: "Owner admin"
      url: "http://admin.example.test/"
      note: "sign in with the stand token in the stand's output"
  seed: "an empty client with a small token cap"
  # Generated files this project TRACKS, which running it will touch. Anything
  # already gitignored never counts. Leave empty unless a run trips the gate on
  # a file nobody edited — `verdict tree --show` names what is dirty.
  tripwire_ignore: ["__pycache__", "*.pyc"]

# Optional. The diagrams the owner reads instead of the code, and what they
# are checked against. Omit the whole block and no spec phase exists. Format
# and example: docs/diagrams-format.md.
spec:
  # journeys: spec                   # optional behavior index, proposals and acceptance walks
  c4: spec/c4                        # LikeC4 sources; omit for no diagrams
  likec4: "npx --no-install likec4"  # how to run the LikeC4 CLI
  contract:
    source: generated                # generated | contract-first
    file: spec/contract/openapi.yaml # OpenAPI, JSON or block-style YAML
    cmd: "npm run openapi"           # generated only: writes `file`
  decisions: spec/decisions          # ADRs
  prefixes: ["BT"]                   # rule-ID prefixes: BT-4 = Bonus Time, rule 4
  tests: ["tests/**/*.test.ts"]      # where test names carry rule IDs
  strict: false                      # true: open questions fail the final check
  gates:
    draft: owner                     # owner | auto — approve scenarios before the build
    final: auto                      # owner | auto — read the final spec before close

# Optional. Which model each spawned role runs on. Every role has a TIER —
# top, middle or low — and each runtime maps the tier to a model, so one
# config works in Claude Code and in Codex. Omit the whole block for the
# shipped tiers on Claude's defaults. Table, defaults and resolution order:
# docs/models.md. A QUALITY dial that happens to be a cost dial; see "Keys
# that carry weight".
models:
  roles:                # role → tier; only the roles you move
    implementer: middle # shipped: reviewer, spec-reviewer, spec-writer, security-hunter = top;
                        #          implementer, acceptance, security-refuter = middle
  # claude:             # tier → Claude model; defaults top=opus middle=sonnet low=haiku
  #   low: haiku
  codex:                # tier → exact Codex model (+ optional reasoning effort);
                        # no defaults — without these the tiers do nothing in Codex
    top:    { model: your-codex-model, effort: high }
    middle: { model: your-codex-model, effort: medium }
    low:    { model: your-small-codex-model, effort: low }

git:
  main: main
  branch_prefix: "task/"
  pr: true
```

Work tickets across several shared repositories use a `workspace` block instead:
[ticket mode](ticket-mode.md).

Optional [behavior journeys](journeys.md) use `spec.journeys: spec`.
[Worktree settings](worktrees.md) are optional. The skills pass configuration
to helpers as flags. Existing sequential plans need no new settings.

[Adaptive execution](adaptive.md) is optional. Start with the
[registry example](examples/adaptive.aikit.yml). The owner controls check
commands and minimum coverage. A classifier can only recommend registered IDs.

## Keys that carry weight

**`plan.markers`** — the plan is written for a human, so aikit matches its
words rather than imposing a schema. `milestone` must NOT match a step or a
plain section heading: milestones are the unit that merges and goes through
acceptance, steps are the unit that goes through review, and a marker that
matches both silently turns every step into a milestone. Keying on the status
glyph is what keeps them apart. The defaults above are the Russian
wording of the project this pipeline grew in; a project writing its plan in
English sets `done_when: "Behaviour"`,
`acceptance: "acceptance"`, `yes: "yes"`, `no: "no"`. A project set up earlier may
keep `Готово, когда` or `Done when` here: new specs then use those words as the
name of the section.

**`zones[].paths`** — a **routing key, not a permission fence.** It answers
"which `verify` and which `rulebook` apply to this change", and nothing more.
Files belonging to no zone are normal — a `Makefile`, CI config — and a change
touching only those runs `verify_all`. In particular an agent is not confined
to the paths of the zone it was given: a zone whose `verify` is
`unittest discover -s tests` is *pointing at* `tests/`, so a step that writes a
test there is in scope even when `paths` lists only the source tree. A reviewer
reading `paths` as a write boundary files an inflated scope violation, which is
the most expensive false positive there is — it burns a whole round.

**`zones[].verify`** — the single most-used key. The step loop's self-gate
runs the changed zone's command; a reviewer is told to run it itself rather
than trust a claim. A zone whose verify command is missing or wrong turns
every review round into a reading exercise.

**`review.spec`** — `auto` is also what an absent key means. Before a milestone
is built, a fresh reviewer looks for cases it misses and contradictions with the
code ([spec-review.md](spec-review.md)). A question only the owner can answer
stops an unattended run, even with `spec.gates.draft: auto`. Set `off` for a
project whose specs are reviewed elsewhere.

**`models`** — every role ships with a tier ([models.md](models.md)): the
reviewer, spec-writer and hunter on `top`, the builder, acceptance and refuter
on `middle`. The temptation is to move the reviewer down: it reads a diff
against a rulebook, which sounds like undemanding work. It is not. The reviewer is the gate, and the whole claim of this pipeline is that
nothing passes on the author's own word — a gate that misses things returns the
project to exactly the state it was in before, while still costing a round.
Move the implementer or the acceptance agent to `low` first if you are trimming
spend — and watch whether the step notes start showing more review rounds,
because each extra round is another `top` reviewer pass and can cost more than
the cheaper builder saved. Treat lowering the reviewer as a decision to revisit the moment
`<tracker>/<milestone>/acceptance.md` starts collecting "acceptance missed
this" lines.

**`acceptance.stand`** — must bring up a DISPOSABLE stand and must never
point at production. The acceptance agent clicks everything, types a
thousand characters into fields, and abandons flows halfway on purpose. That
belongs somewhere that gets torn down afterwards.

**`acceptance.truth`** — read-only, one `SELECT`, no write privileges *in the
database role*, not merely by instruction. This is what separates "works"
from "works, but lies", and an acceptance agent that could write a row would
one day help itself to one instead of reporting that the button didn't
create it.

**`acceptance.tripwire_ignore`** — the acceptance agent holds editing tools, so
the gate checks the repository did not move during its run. Using a product
mutates a repository, though: this is the list of generated paths that do not
count. Keep it short. Every entry here is a place the tripwire stops watching.

**`acceptance.entrypoints`** — addresses and human-facing notes only. If a
reader could learn from this block WHICH FILES changed, it is over-specified
and the acceptance phase is worth less.

**`spec`** — the spec is frozen while a milestone is built and reconciled once
after its last step, so `bin/spec check` belongs in **no** `verify` command:
mid-build, code and the approved scenarios disagree by design. `spec.tests`
should match test files only — a rule ID found in a source file does not count
as a test. `spec.gates.draft: owner` is what makes an autopilot run wait for
the owner at every milestone; set it to `auto` for a run that must not stop,
and the draft is then reviewed after the fact, in
`<tracker>/<milestone>/spec-review.md`. A generated contract is committed: its
diff is what the owner reads instead of the routes.

## Codex runtime overrides

Codex reuses this configuration and its existing zones, evidence, stand and
truth commands. Tiers map to Codex models through `models.codex` (above). For a
single role that must run on an exact model regardless of its tier, the
per-role overrides still win:

```yaml
runtime:
  codex:
    models:
      # Use exact model identifiers available to your Codex installation.
      implementer: your-codex-model
      reviewer: your-codex-model
      acceptance: your-codex-model
      security-hunter: your-codex-model
      security-refuter: your-other-codex-model
```

Omit overrides to use the current orchestrator model when its exact supported
identifier is observable, passed explicitly to the CLI runner. If unavailable,
disclose use of the account's CLI default rather than guessing from the agent's
identity. Never translate `opus`, `sonnet` or `haiku` automatically. See
[the Codex runtime contract](codex-runtime.md) for model precedence, installation
paths, agent isolation, and local snapshot reviews without commits.

## What aikit does NOT read

No key the acceptance agent is handed points at source files, module names, or
a diff. (`spec.tests` and the diagrams' `metadata { path }` do name code — they
are for the spec check and the spec-writer, and `acceptance-loop` never passes
them on.) The acceptance agent could read the source — a shell alone is enough — but nothing here tells it
where to look, and the gate accepts only evidence the PRODUCT produced.
Reading the implementation earns it nothing and costs the check.
