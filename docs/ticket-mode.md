# Ticket mode: work in repositories that are not yours alone

`/aikit:ticket KEY-123` runs the pipeline on one tracker ticket. Use it when

- the code lives in shared repositories, where aikit's files must not appear;
- one ticket may change several repositories;
- work is numbered by a tracker, not by a plan of milestones.

For a project of your own, use the plan and `autopilot`.

## The layout

```
workspace/
├── aikit.yml                      the `workspace` block, below
├── tasks/KEY-123-short-name/      private: spec, notes, reviews, evidence
│   ├── SPEC.md
│   ├── aikit/
│   └── acceptance/
└── worktrees/KEY-123-short-name/  shared code, one checkout per repository
    ├── app/
    └── sdk/
```

A session may start in any checkout: `bin/ticket` looks for `aikit.yml` in the
folders above.

## The config

```yaml
version: 1
language: en

workspace:
  ticket: "KEY-[0-9]+"             # what a ticket key looks like
  task: "tasks/{name}"             # {name} is the folder: KEY-123 or KEY-123-short-name
  code: "worktrees/{name}"         # holds one checkout per repository
  spec: SPEC.md                    # optional, this is the default
  read: "how to read a ticket: a tool, an MCP server, a command"
  open: "command that creates the checkouts and the task: {ticket} {slug} {repos}"
  opens_session: false             # true: `open` starts a session in the checkout
  commit: "{ticket}: <what changed>"
  final_review: ""                 # optional skill, run once before acceptance

repos:                             # every repository a ticket may change; other checkouts are read only
  app:
    base: origin/main              # what the ticket's branch is compared with
    rulebook: CLAUDE.md            # inside the checkout
    verify: "./gradlew check"      # run in the checkout; or a rule for choosing the command
  sdk:
    base: origin/main
    rulebook: CLAUDE.md
    verify: "./gradlew test"

review:
  spec: auto
  rounds: { develop: 3, fix: 2, spec: 2 }

acceptance:                        # as in config.md, plus `devices`
  rounds: 3
  budget: { actions: 120, minutes: 45 }
  devices: "what the stand may run on, the default first, and what is never touched"
  stand: { kind: skill, up: "…", down: "…" }
  hands: { kind: mcp, use: "…" }
  truth: { kind: command, use: "…" }
  entrypoints: []
  seed: "…"
```

`models` works as in [config.md](config.md). `zones`, `plan`, `tracker`,
`evidence`, `git`, `spec` and `adaptive` are not read in this mode.

## What a program checks

| Command | Fails when |
|---|---|
| `bin/ticket status KEY-123` | the key is not one of this workspace, or several tasks share it |
| `bin/ticket approved KEY-123` | there is no spec, or its heading has no `· approved <date>` |
| `bin/ticket tree KEY-123 --expect V` | code moved in any checkout during an acceptance run |
| `bin/ticket clean KEY-123` | a pipeline file or a mention of the pipeline is in the code or a commit message |
