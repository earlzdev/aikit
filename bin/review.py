"""Review report contract and restartable, per-step round ledger."""
import re
import subprocess
from collections import Counter

from aikit_state import digest, lock, read, require, write


def parse_review(text):
    lines = text.strip().splitlines()
    require(lines and sum(line.strip().startswith("VERDICT:") for line in lines) == 1,
            "expected one verdict")
    match = re.fullmatch(r"VERDICT: (?:CLEAN|(\d+) critical, (\d+) high)", lines[-1])
    require(match, "invalid final verdict")
    critical, high = map(int, match.groups("0"))
    counts = Counter()
    fingerprints = []
    for line in lines:
        cells = [c.strip().strip("*`").lower() for c in line.strip().strip("|").split("|")]
        if cells[0] in ("critical", "high"):
            require(len(cells) >= 4 and all(cells[:4]), "incomplete blocking issue")
            counts[cells[0]] += 1
            fingerprints.append(re.sub(r":\d+(?::\d+)?$", "", cells[1]) + " " + " ".join(cells[2].split()))
    require(counts["critical"] == critical and counts["high"] == high,
            "verdict disagrees with the issues table")
    return fingerprints


def review(args):
    require(args.cap >= 1 and args.round >= 1, "positive cap and round required")
    text = args.report.read_text()
    issues = parse_review(text)
    if args.expect_commit:
        def git(*argv):
            result = subprocess.run(["git", *argv], text=True, capture_output=True, timeout=30)
            require(result.returncode == 0, result.stderr)
            return result.stdout.strip()

        require(git("rev-parse", "HEAD") == args.expect_commit, "reviewed commit changed")
        require(not git("status", "--porcelain"), "integration review requires a clean checkout")
    with lock(args.ledger.with_suffix(".lock")):
        ledger = read(args.ledger) if args.ledger.exists() else {"cap": args.cap, "rounds": []}
        rounds = ledger["rounds"]
        binding = getattr(args, "binding", None)
        if not rounds and binding:
            ledger["adaptive"] = binding
        require(ledger.get("adaptive") == binding, "review step changed")
        if binding and args.cap > ledger["cap"]:
            ledger["cap"] = args.cap
        require(ledger["cap"] == args.cap, "review cap changed")
        if args.round == len(rounds) and rounds and digest(text) == rounds[-1]["hash"]:
            require(rounds[-1].get("commit") == args.expect_commit, "cannot reuse review for another commit")
            if binding:
                require(rounds[-1].get("record") == args.record, "cannot reuse review after verification changed")
            return rounds[-1]
        require(args.round == len(rounds) + 1 and (not rounds or rounds[-1]["decision"] == "fix"),
                "out of sequence or review already stopped")
        previous = {issue for r in rounds for issue in r["issues"]}
        decision = "clean"
        if issues:
            decision = "disagreement" if previous.intersection(issues) else "cap" if args.round >= args.cap else "fix"
        entry = {"round": args.round, "decision": decision, "issues": issues, "hash": digest(text)}
        if binding:
            entry["record"] = args.record
        if args.expect_commit:
            entry["commit"] = args.expect_commit
        rounds.append(entry)
        write(args.ledger, ledger)
        return entry
