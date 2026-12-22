---
name: review
description: Run one of aikit's independent reviews by hand, in any repository, with or without aikit.yml. "spec" reads a spec or plan before the build and finds missing cases, contradictions and silent decisions; "code" checks a finished change against its task and runs the checks. Leaves no aikit files in the project and commits nothing.
argument-hint: "spec [file] | code [base ref]"
disable-model-invocation: true
---

# review — one independent review, by hand

In Codex, first read [the runtime contract](../../docs/codex-runtime.md).
Its dispatch, model and binary discovery rules replace the Claude-specific ones.

<!--
WHAT: the two reviewers without the pipeline around them.
WHY:  a repository can have a workflow of its own — its own plan format, rules
      and hand-in steps — and still want a reader who is not the author. Asking
      it to adopt aikit.yml, a tracker and a spec for that is asking too much.
HOW:  §1 what holds for both, §2 spec, §3 code. The owner starts it; no
      workflow and no model does.
-->

The argument is `spec` or `code`; `plan` means `spec`. Without one: `spec` when
there is an unbuilt spec or plan and no change yet, `code` when there is a change. If both fit, ask.

## 1. What holds for both

- **`aikit.yml` is optional.** If it exists, take the plan path, zones, checks,
  language and models from it. If it does not, take the rules and commands from
  `CLAUDE.md` or `AGENTS.md`. Never create it, and do not suggest `/aikit:init`.
- **Nothing is left behind.** Reports and the ledger go to a new directory
  outside the repository: the session's scratch directory, or `mktemp -d`. It
  is `<S>` below. Write no tracker, evidence, spec or step notes, even if the
  project has an `aikit.yml`. The result goes in the chat.
- **The project's own workflow stays in charge.** Do not commit, stage, push or
  open a pull request. Do not start another aikit skill.
- **The reviewer is fresh every round and cannot edit.** If the agent type is
  missing, stop and say so. A general agent told not to edit is not the same.
- `$AIKIT` is the plugin's root, two directories above this file. Models:
  [models.md](../../docs/models.md) §3; both reviewers are tier `top`.

## 2. `spec [file]`

The file is the one named, or the spec or plan the project's rules point to. Its
format is the project's: do not ask for aikit's sections, an architecture line
included. A silent architecture choice is still a finding. If you
cannot tell which, ask.

Follow [spec-review](../../docs/spec-review.md) §2 and §3 with these
differences: the ledger and reports live in `<S>`, the cap is 2, §4's record is
not written, and `review.spec: off` does not apply because the owner asked. A
file without milestones is reviewed whole; with them, review the next unbuilt
one. If the file lives apart from the code it changes, give the reviewer the
absolute paths of both.

Fix what §3 lets you fix in that file, in the format the file already has.
Then report: the questions first, then what you changed, what you rejected and
why, and the Mediums you left.

The review does not approve the spec. That is still the owner's word, so do not
start building.

## 3. `code [base ref]`

1. **Task.** The request word for word: from this conversation, the plan or the
   ticket the project works from. Nothing to be found: ask. Never review
   against a task you made up.
2. **Base.** The ref named, or the merge base with the branch this work goes
   into. The change is `git diff <base>` *plus* the untracked files from
   `git ls-files --others --exclude-standard`. Unrelated edits in the tree: name
   them and leave them out.
3. **Checks.** The narrowest documented commands that build and test what
   changed. Run them yourself first, output to a file in `<S>`, and fix what
   fails. No documented command: say so, and tell the reviewer.
4. **Round N of 3.** Spawn a fresh `reviewer` with: the task verbatim; the
   repository's absolute path and the commands from 2; the rule files; the
   exact checks, to be run by the reviewer, with output to `<S>`; the severity
   ladder from [step-loop](../step-loop/SKILL.md), pasted; that there is no
   `aikit.yml` when there is none; that nothing may be written in the
   repository beyond what the checks themselves produce; that secrets are not
   to be opened or printed; and from round 2, the previous report plus the
   findings you rejected, with reasons.
5. **Gate.** Save the report unedited, then
   `"$AIKIT/bin/verdict" review <S>/round-N.md --ledger <S>/ledger.json --round N --cap 3`.
   0: done. 1: fix and go again. 2: stop, or for a malformed report ask the same
   agent once to resend it. The exit code decides, not your reading.
6. **Fix.** Open the code behind each Critical and High first. If it holds, make
   the smallest fix and rerun the checks. If it does not, leave the code, keep
   the reason. If you rejected every blocking finding, stop and show both
   positions. Collect Medium and Low; do not fix them.
7. **Report.** The outcome and the number of rounds, what was fixed with
   `file:line`, what is open or disputed, the Medium and Low list, which checks
   the reviewer ran, and what nobody checked. Fixes stay uncommitted.
