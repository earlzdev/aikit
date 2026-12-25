# From one sentence to a product walk

Open the [two-feature example](examples/behavior/README.md). Select a feature
for details, or follow a case to its interaction diagram. The index is generated.
Each capability owns one short Markdown file. Start with one feature.

Opt in with `spec.journeys: spec` in aikit.yml. The value is a project-relative
directory. Substitute it for SPEC below. Keep existing C4, contract, ADR and
plan paths. If no journey block is present the existing process still applies.
Run commands at the project root using the installed plugin binaries.

## Describe the current behavior

`SPEC/capabilities/bonus-time/spec.md` might contain this case.

```markdown
# Bonus time · Parents reward children for finishing tasks

## J-2 Repeat approval
Given: Two parents opened the same pending request
When: Both approve from those screens
Then: Both see Approved
Then: The child receives the reward only once
Walk: Check the balance after the first approval and refresh it after the second.
Rules: BT-3, BT-4
Diagram: bonus.c4
```

Use one stable ID per journey across the project. Give each observable outcome
its own Then line. Specify actors in Given or When. Walk, Rules and Diagram
are optional. Put file links relative to SPEC. Keep setup and actions in
product language. An open `Question: ...` blocks approval of an affected case.
Keep the field names stable and write their contents in the project's language.
Initialize from owner-confirmed behavior, mark uncertain items and preview
`bin/spec journeys index --spec SPEC` before writing the generated SPEC/README.md.
A test carrying a rule ID is a useful clue. It cannot supply an observed walk.

## Change one capability

The plan owns motivation, tasks and the rules no journey states. Keep optional proposal
or design notes and ADR references in SPEC/changes/M12/. Start from a copy of
each affected capability at `SPEC/changes/M12/capabilities/<name>/spec.md`.
Edit only those copies. The helper computes the delta including renames by ID.
For a removal, supply `changes/M12/removals.md` with an ordinary title and a
negative walk using each removed ID. Keep a title-only file to retire all
journeys in a capability. Never reuse retired IDs.

```sh
bin/spec journeys preview M12 --spec SPEC
bin/spec journeys approve M12 --spec SPEC --decision owner
bin/spec journeys verify M12 --spec SPEC
```

Show the owner the diff, affected walks, new rules and unresolved decisions.
Run approve only after explicit approval or with --decision auto if the project
chose that gate. An approval record captures the relevant current content
digest, candidate text, initial Git revision, selected cases and decision.
Keep it with the change. Verify before resuming and at step boundaries.
If a base, selected journey or proposal changed, stop and preview again.
An approval record is local workflow data, not a signed authorization.

Check rule references with `bin/spec check --mode final --journeys SPEC
--change M12 --tests "tests/**/*.py" --prefix BT`, substituting the project
globs and prefixes. Draft mode lists missing tests as planned. Final mode
blocks. Without --change this checks the current catalogue.

## Walk and verify

1. After synchronization start the stand, archive prior evidence and record
   `bin/verdict tree`. Then run `bin/spec journeys walk M12 --spec SPEC`.
   Append the same --tree-ignore flags to both commands and the gate. Include
   the configured tracker glob for bookkeeping written after acceptance.
2. Pass the JSON to the blind acceptance agent as part of the owner scenario.
   Check product wording for leaks first. Retain the milestone's own rules
   and exploratory probes. The report echoes walk_id at its top level and
   adds one ordinary checklist item per generated label verbatim, with passed
   and capture evidence. The agent never reads a spec or implementation file.
3. Add `--journeys SPEC --expect-tree DIGEST` to the normal verdict gate.
   Missing, duplicate, stale and failed outcomes block. To record an unavailable
   stand use `bin/spec journeys blocked M12 --spec SPEC --reason "no second device"`
   after generating the walk. Use `status` with the same milestone to inspect.
   Each new round needs a fresh walk. Keep the report and captures in the
   ignored evidence directory. Round state is private to this Git checkout.
4. After the final checks and before modifying the plan, committing or moving
   captures, use `bin/spec journeys promote M12 --spec SPEC`. This requires
   the current successful walk, archives the change with a record of attempts
   and capture hashes, and rebuilds the index. Retry the same command after
   an interruption. Reserve SPEC/README.md for generated content. In a feature
   worktree defer promotion to the integration candidate and repeat the walk
   there. The skill still owns review, owner gates and verification.

For architecture rules, list the project's executable boundary checks in
verify_all and the relevant zone verify commands. For example, test a forbidden
module dependency with the project's build tools. Record the reasoning in
an Architecture Decision Record (ADR) when future readers will need it.
