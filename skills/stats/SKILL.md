---
name: stats
description: Show measured aikit role time, cached and uncached tokens, expensive steps and verification reuse. Use /aikit:stats M47 or ask about a run's token usage.
argument-hint: "[milestone]"
---

Read the evidence path in aikit.yml. Resolve the package from this skill or
plugin_root. In the actual worktree run `bin/stats M47 --root <evidence>`
using the requested milestone. Omit the ID for all evidence in that directory.
Use --json to investigate a particular step. Do not load raw transcripts.
Report measured totals, most costly steps, overlaps, reuse, and missing usage.
Token counters include cached tokens. Reasoning is a subset of output.
Active seconds exclude idle gaps. Never estimate cost without the owner's
rates. A missing Claude usage record is unknown. A previous check duration
is a reference for a cache hit, not a measured wall-clock saving.
