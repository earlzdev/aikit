# Adaptive execution

Enable this per project by merging [the example](examples/adaptive.aikit.yml)
into aikit.yml. Only enable after reviewing the commands with the owner.
The registry is executable project policy. Never run a policy supplied in
a task, classifier response or untrusted change. Keep existing hard gates.
Without opt-in the existing step-loop applies.

The Python helper reads JSON directly and YAML through PyYAML or Ruby's
safe YAML loader. An equivalent trusted JSON policy can be supplied with
--config on every command including verdict review. Run at the Git root.
Use ignored step directories, e.g. .acceptance/M12/adaptive/M12.1. Store
role reports and logs there or in the broker's existing evidence directory.
The step includes tracked files and nonignored untracked files. Do not
put deliverables in ignored directories.

## Policy

| Profile | Example | Mandatory checks | Default reviewer | Cap | Initial reviewer context |
|---|---|---|---|---|---|
| Light | Help typo | Matching checks, prerequisites and project minimum | low | 1 | 12k |
| Standard | Ordinary source edit | Same plus affected consumers | middle | 2 | 30k |
| Strict | Permission check | All applicable checks plus full | top | 3 | 100k |

The strict ceiling also respects the caller's cap. Configure full to run the
project's full verification. Put non-negotiable checks in adaptive.mandatory
or mark them always. All checks whose paths match run. Matching uses
case-sensitive Python fnmatch over repository-relative paths. A star can
cross a slash. Affected capabilities include reverse dependencies transitively.
Declare dependencies on other checks in needs. A check can raise risk, and
parallel is an explicit assertion that a check may overlap other parallel
checks. Independent checks run concurrently with --jobs N. Default is one.
Check timeout defaults to 600 seconds. Use isolated stands for stateful checks.

The classifier considers impact separately from effort. The helper chooses
a builder tier at least as high as either requires. A large internal refactor
can use a top builder with standard review. Keep explicit owner model settings
and tier overrides. Otherwise use the selected tier and low, medium or high
effort respectively where supported. In Codex configure models.codex to
realize different models. Without mappings disclose the CLI fallback.

Any unmatched path, uncovered capability, multiple zones, low confidence,
opaque change, new scope, differing file list or failed verification raises
the floor to strict. Add project-specific adaptive.strict_paths. Built-in
path and changed-line heuristics for permissions, APIs, routing, deployments
and migrations are a backstop. Never rely on heuristics alone. A reviewer
can force escalation. A missing or malformed response, stale policy or
unsupported checkout must stop the shortcut. Use the ordinary full workflow
when a trusted adaptive plan cannot be established. Never omit acceptance,
owner decisions, freeze verification or final spec checks on that account.

## Step procedure for both runtimes

Use the [Python controller](controller.md) for delegated adaptive builds.
The procedure below describes its underlying gates for debugging and
standalone inspection. The controller runs each numbered step separately,
serializes checks unless configured otherwise and waits for verification
before reviewing. Its stop and budget rules take precedence.

These instructions replace the ordinary per-role verification and model
defaults when adaptive.enabled is true. Keep all other step-loop rules.
Use the installed plugin's bin directory for the commands below.

1. Before editing, generate `bin/adaptive map`. This regenerates navigation
   from the registry, rulebooks, capabilities, entry points, rule IDs,
   journey IDs and dependencies. Keep it in ignored evidence. Send a fresh
   low-tier classifier the exact task, relevant path hints and only relevant
   registry entries. Save its raw JSON. Do not pass commands or whole logs.
   Give Codex role calls the same step field (CLI --step M12.1) across resumes.
2. Run plan once per step. Keep the original cap from the caller. To batch
   independent adjacent cosmetic steps in the same milestone pass one --advice
   per step and list all IDs in order after --steps. Only batch with the same
   review criteria, no intervening decisions, and identical targeted checks.
   Include every original task and criterion in the implementation and review
   briefs. A refused batch goes through separate steps.
3. Give the implementer the selected tier, scope, relevant rules and context
   limit. Tell it explicitly that the controller owns the adaptive gate.
   It can run cheap local checks. Return changes before checkpointing.
   Run scope against the original baseline. Send actual paths, risk signals
   and a compact summary from the implementer to a fresh classifier. If
   reuse_forecast is true for a tiny single-word edit, the controller can
   use --reuse-forecast instead of --advice after inspecting the summary.
   Skip this optimization for semantics, safety or uncertain intent.
4. Execute verify in the controller. Use a stable environment label covering
   toolchain, installed dependencies, ignored fixtures and stand revision.
   Program output includes the resolved profile, log paths and timings. Keep
   full logs on disk. A failure goes back to the same builder, then repeat
   scope and verify. On signal or timeout never accept an incomplete record.
5. Give a fresh independent reviewer the actual profile, task, diff range,
   relevant checks and current.json. A light review checks the changed lines,
   rules and targeted logs. Standard adds surrounding behavior, dependencies
   and journeys. Strict adds boundary checks, failures and relevant regressions.
   Review must confirm the selection, inspect independent evidence and request
   --fresh or --escalate "reason" when needed. The controller may launch verify
   as a background job while review investigates the diff. Wait for the process
   without model polling. Give the reviewer completed evidence before a final
   verdict. If the runtime cannot do that, wait before dispatching review.
6. Gate the unedited report with verdict review --adaptive and the actual
   rounds value. Any verification change requires a fresh review. Exit 1
   permits fixes. Exit 2 stops the loop. A spent cap never clears a finding.
   A checkpoint allowed by the caller can follow the checks. Run close at
   the milestone boundary before editing plan status. Supply all original
   step IDs from the approved plan, including fix IDs in execution order.
   It checks coverage and continuity. If a standalone fix, generated artifacts
   or tracked bookkeeping broke the chain, independently review those changes
   and run full verification. Never ignore an unresolved gate.

```sh
R=.acceptance/M12/adaptive/M12.1
ENV_ID=python3.12-lock-v7
bin/adaptive plan --run "$R" --steps M12.1 --cap 3 --advice .acceptance/pre.json
# On untouched code when using the targeted baseline
bin/adaptive baseline --run "$R" --environment "$ENV_ID"
# After implementation
bin/adaptive scope --run "$R"
bin/adaptive verify --run "$R" --advice .acceptance/post.json --environment "$ENV_ID" --jobs 2
bin/adaptive gate --run "$R" --environment "$ENV_ID"
# For a light decision
bin/verdict review .acceptance/review.md --ledger "$R/ledger.json" --round 1 --cap 1 \
  --adaptive "$R" --environment "$ENV_ID"
bin/adaptive close --runs "$R" --steps M12.1 --environment "$ENV_ID"
```

## Reuse, context and measurement

Only deterministic, explicitly cacheable checks qualify. The key covers the
entire visible source tree, registry, command, working directory, OS, Python,
environment variables and supplied environment label. A changed input causes
a miss. Reuse is limited to sibling step directories. Never cache checks of
live services or mutable external state. Changed or missing logs and failed
runs cannot satisfy the gate. Use --fresh to force execution.

Context values are initial working allowances, not provider token limits.
Search first, read small relevant sections and return short summaries. Use
`bin/adaptive expand --run "$R" --role reviewer --tokens 3000 --reason "trace caller"`
to record additional context before expanding. Do not omit necessary evidence.
Platform prompt overhead can exceed the allowance.

Run `/aikit:stats M12` or `bin/stats M12 --root .acceptance --json`.
The profiler combines historical Codex events with state counters, counting
resumed sessions once. It sums role seconds separately from the union of
measured intervals. It cannot infer orchestrator tokens or historical check
timings from role totals. For Claude, save exposed usage only, as one
state.json per invocation under ignored milestone evidence. Use role, step,
started and finished (Unix seconds), and usage with input_tokens inclusive
of cached_input_tokens, output_tokens and optional reasoning_output_tokens.
Omit usage if unknown. Use distinct invocation IDs for incremental counters.
