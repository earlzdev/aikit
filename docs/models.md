# Models — which tier each role runs on

<!--
WHAT: the one place that decides which model a spawned aikit role runs on.
      Every skill that spawns a role resolves its model HERE and nowhere else.
WHY:  aikit runs on more than one runtime (Claude Code, Codex CLI), and model
      names are runtime-specific and short-lived. So a role is pinned to a
      TIER — top, middle or low — and each runtime maps the tier to a model.
      Before this, every role inherited the session's model: an Opus session
      paid Opus rates for every builder turn, and on a small subscription the
      bulk work ate the budget the plan and the gate needed.
HOW:  §1 the shipped role → tier table; §2 tier → model per runtime; §3 the
      order a spawner resolves it in; §4 what not to do.
-->

## 1. Roles and their tiers

| Role | Tier | Why this tier |
|---|---|---|
| `classifier` | **low** | A short, fresh assessment with no project exploration. |
| `reviewer` | **top** | The gate. Nothing passes on the author's word; a gate that misses things costs a round and still lets the defect through. |
| `spec-reviewer` | **top** | Finds what the plan does not say. It reads little, and a hole it misses is built, tested and reviewed before anyone sees it. |
| `spec-writer` | **top** | Draws what the owner approves instead of reading code. A wrong scenario is built faithfully. |
| `security-hunter` | **top** | Finding a real, replayable exploit is the hardest reasoning aikit asks for. |
| `implementer` | **middle** | Most of the tokens. Its work is checked by the verify command and the reviewer on every round. |
| `acceptance` | **middle** | Long and mostly mechanical: walk the product, capture evidence. The gate is mechanical too. |
| `security-refuter` | **middle** | Replays a proof of concept and tries to disprove it. A tier different from the hunter's is the point: a second set of weights. |

With [adaptive execution](adaptive.md), use the resolved builder and reviewer
tiers where the owner has no explicit override. The classifier defaults to low.

The orchestrating session — `plan`, `autopilot`, `init` — is not spawned and has
no tier: it runs on whatever model the owner started the session with. Start
planning on the strongest model you have; that is the one decision every later
agent inherits the consequences of.

Override a role's tier per project:

```yaml
models:
  roles:
    implementer: low        # top | middle | low
```

Lower the reviewer last, if at all — see "Keys that carry weight" in
[config.md](config.md).

## 2. Tiers and their models, per runtime

**Claude Code.** Defaults, as aliases that always resolve to the current model
of that line:

| Tier | Model |
|---|---|
| top | `opus` |
| middle | `sonnet` |
| low | `haiku` |

**Codex CLI.** No defaults. Codex model identifiers change too often to ship,
and the runtime contract forbids guessing one. The owner writes them once, and
may give each tier a reasoning effort as well — on one strong model, effort is
the tier:

```yaml
models:
  codex:
    top:    { model: <codex-model>, effort: high }
    middle: { model: <codex-model>, effort: medium }
    low:    { model: <codex-model-small>, effort: low }
```

A tier entry is either a bare model string or `{ model, effort }`; either key of
the mapping may be omitted. Override the Claude defaults the same way under
`models.claude` (an `effort` there is passed as the spawn's effort).

## 3. Resolving a role's model — the order

For role R on the current runtime, take the first that applies:

1. **An explicit per-role model** the owner wrote, valid for this runtime:
   - Codex: `runtime.codex.models.<R>`.
   - Claude: the older keys, still honoured — `review.model.implementer`,
     `review.model.reviewer`, `acceptance.model`, `security.model` (hunter).
     They are Claude aliases, so Codex ignores them.
2. **The role's tier**: `models.roles.<R>` if set, otherwise §1's table.
3. **The tier's model on this runtime**: `models.<runtime>.<tier>` if set,
   otherwise §2's default. On Codex with no entry for the tier, fall back to the
   runtime contract's rule — the orchestrator's exact model if observable,
   otherwise the account's CLI default — and **say so in the report**: the tier
   was not honoured, every such role ran on one model.

Pass the result as the spawn's model (Claude: the Agent tool's `model`, plus
`effort` when the tier names one; Codex: `run_role`'s `model` and `effort`, or
`codex-kit run --model --effort`). A held implementer keeps the model it was
spawned with for every round of its step; the runner refuses a resume that
changes model or effort.

Name the resolved model per role once, in the run's report or the step notes,
so a quality problem can be traced to the tier that produced it.

## 4. Do not

- **Pick a model of your own.** The tier table and the owner's config decide;
  an orchestrator that "saves" by moving the reviewer down has removed the gate.
- **Translate across runtimes.** `opus` means nothing in Codex and a Codex
  identifier means nothing in Claude Code. An unmapped tier falls back as §3
  says; it is never guessed.
- **Substitute silently.** A configured model the account rejects is a
  blocker, reported as one — not a reason to try another model.
