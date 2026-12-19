"""Opt-in behavior specs. The change is an overlay of complete capability files."""
import argparse
import difflib
import json
import re
import secrets
import subprocess
import sys
from pathlib import Path

from aikit_state import digest, identifier, inside, lock, read, require, snapshot, write


def parse(text):
    lines = text.strip().splitlines()
    require(lines and lines[0].startswith("# ") and lines[0][2:].strip(), "missing capability title")
    items = {}
    item = None
    for line in lines[1:]:
        if not line.strip():
            continue
        if line.startswith("## "):
            key, sep, title = line[3:].partition(" ")
            identifier(key)
            require(sep and title.strip() and key not in items, f"invalid or duplicate journey {key}")
            item = items[key] = {"title": title.strip(), "then": [], "rules": []}
            continue
        field, sep, value = line.partition(": ")
        field = field.lower()
        require(item and sep and value.strip() and field in
                ("given", "when", "then", "rules", "diagram", "walk", "question"), f"unexpected line: {line}")
        if field == "then":
            require(value not in item[field], "duplicate outcome")
            item[field].append(value)
        elif field == "rules":
            require(not item["rules"], "duplicate rules")
            item[field] = [identifier(k.strip()) for k in value.split(",")]
        else:
            require(field not in item, f"duplicate {field}")
            item[field] = value
    for key, row in items.items():
        require(row.get("given") and row.get("when") and row["then"], f"incomplete journey {key}")
    return lines[0][2:], items


def documents(folder):
    require(not folder.is_symlink(), f"unexpected symlink {folder}")
    return {identifier(p.parent.name): inside(folder, p).read_text()
            for p in sorted(folder.glob("*/spec.md"))}


def catalogue(root, docs):
    all_rows = {}
    for cap, text in docs.items():
        _, rows = parse(text)
        for key, item in rows.items():
            require(key not in all_rows, f"duplicate journey {key}")
            if "diagram" in item:
                require(inside(root, item["diagram"].split("#")[0]).is_file(), f"broken diagram for {key}")
            all_rows[key] = dict(item, capability=cap)
    return all_rows


def index(root):
    docs = documents(root / "capabilities")
    catalogue(root, docs)
    last = {}
    for path in sorted((root / "archive").glob("*/walk-result.json")):
        result = read(inside(root, path))
        require(result.get("status") == "Passed", f"unverified archive: {path}")
        for key, fingerprint in result["items"].items():
            if key not in last or result["sequence"] > last[key][0]:
                last[key] = (result["sequence"], fingerprint, path)
    lines = ["# Product journeys", ""]
    for cap, text in docs.items():
        title, items = parse(text)
        lines.extend([f"## [{title}](capabilities/{cap}/spec.md)", "",
                      "| Journey | Given | When | Then | Rules | Last walk |", "|---|---|---|---|---|---|"])
        for key, row in items.items():
            label = f"{key} {row['title']}"
            if row.get("diagram"):
                label = f"[{label}]({row['diagram']})"
            status = "Not run"
            if key in last:
                _, fp, path = last[key]
                state = "Passed" if fp == digest(dict(row, capability=cap)) else "Stale"
                status = f"[{state}]({path.relative_to(root)})"
            cells = (label, row["given"], row["when"], " / ".join(row["then"]),
                     ", ".join(row["rules"]), status)
            lines.append("| " + " | ".join(x.replace("|", r"\|") for x in cells) + " |")
        lines.append("")
    return "\n".join(lines)


def proposal(root, change):
    base = documents(root / "capabilities")
    overlay = documents(change / "capabilities")
    require(overlay, "no proposed capabilities")
    before = catalogue(root, base)
    after = catalogue(root, {**base, **overlay})
    retired = {k for p in (root / "archive").glob("*/approval.json")
               for k in read(inside(root, p))["removed"]}
    require(not retired.intersection(after), "retired journey ID reused")
    delta = {}
    affected = set()
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        if old == new:
            continue
        if not old:
            op = "added"
        elif not new:
            op = "removed"
        elif dict(old, title=new["title"]) == new:
            op = "renamed"
        else:
            op = "modified"
        delta[key] = op
        affected.update((old or {}).get("rules", []))
        affected.update((new or {}).get("rules", []))
    require(delta, "no behavior changes")
    selection = {k: v for k, v in after.items() if k in delta or affected.intersection(v["rules"])}
    removed = [k for k in delta if k not in after]
    if removed:
        _, checks = parse(inside(change, "removals.md").read_text())
        require(set(checks) == set(removed), "supply one absence check per removed journey")
        selection.update(checks)
    preview = "".join("".join(difflib.unified_diff(base.get(cap, "").splitlines(True),
                       text.splitlines(True), f"current/{cap}", f"proposed/{cap}"))
                      for cap, text in overlay.items())
    # Unrelated integrations should not invalidate the approved overlay.
    relevant = set(overlay) | {v["capability"] for v in selection.values() if "capability" in v}
    return {"base": digest({k: base.get(k) for k in relevant}), "overlay": overlay, "delta": delta, "removed": removed,
            "selection": selection, "preview": preview}


def approval(root, change):
    record = read(inside(change, "approval.json"))
    require(not any("question" in row for row in record["proposal"]["selection"].values()), "open questions")
    require(record["milestone"] == change.name and record["decision"] in ("auto", "owner"),
            "invalid approval")
    current = proposal(root, change)
    if record["proposal"] != current:
        diff = difflib.unified_diff(record["proposal"]["preview"].splitlines(True),
                                    current["preview"].splitlines(True), "approved", "current")
        raise ValueError("base or proposal changed, preview and approve again\n" + "".join(diff))
    return record


def build_id(ignore=()):
    return subprocess.check_output([sys.executable, str(Path(__file__).with_name("verdict")), "tree",
                                    *[f"--tree-ignore={g}" for g in ignore]],
                                   text=True).strip()


def brief(record):
    walks = []
    for key, row in record["proposal"]["selection"].items():
        fields = {k: row[k] for k in ("title", "given", "when", "walk") if k in row}
        fields["checklist"] = [f"[{key}.{i}] {outcome}" for i, outcome in enumerate(row["then"], 1)]
        walks.append(dict(id=key, **fields))
    return walks


def verify_walk(root, milestone, raw, tree, evidence, passed, ignore):
    """The expected set comes from approval, never from the agent's report."""
    change = inside(root, "changes/" + identifier(milestone))
    record = approval(root, change)
    state = private_state(root, milestone)
    request = read(state / "walk.json")
    require(list(ignore) == request["ignore"], "tree exclusions changed")
    require(request["approval"] == digest(record) and request["tree"] == tree == build_id(ignore), "stale walk")
    require(raw.get("milestone") == milestone and raw.get("walk_id") == request["id"], "wrong walk")
    checklist = raw["checklist"]
    require(isinstance(checklist, list), "missing checklist")
    actual = [item["item"] for item in checklist if re.match(r"^\[[\w.-]+\.\d+\] ", item["item"])]
    expected = [label for walk in brief(record) for label in walk["checklist"]]
    require(sorted(actual) == sorted(expected), "unexpected or missing journey outcome")
    for walk in brief(record):
        for label in walk["checklist"]:
            matches = [item for item in checklist if item["item"] == label]
            require(len(matches) == 1, f"missing or duplicate outcome {label}")
            passed = passed and matches[0]["passed"] is True
    captures = [item[len("screen:"):] for row in checklist for item in row.get("evidence", [])
                if item.startswith("screen:")]
    for name in captures:
        require(inside(evidence, name).is_file() and (evidence / name).stat().st_size, "empty capture")
    result = dict(request, status="Passed" if passed else "Failed", evidence=str(evidence.resolve()),
                  captures=snapshot(evidence.resolve(), ["verdict.json", *captures]),
                  items={k: digest(v) for k, v in record["proposal"]["selection"].items()})
    out = state / "results" / (request["id"] + ".json")
    require(not out.exists() or read(out) == result, "closed walk, start a new round")
    write(out, result)
    require(passed, "walk did not pass")


def private_state(root, milestone):
    git_dir = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"], text=True).strip()
    return Path(git_dir) / "aikit-walks" / digest(str(root)) / identifier(milestone)


def check_promotion_checkout(milestone):
    common = subprocess.check_output(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                     text=True).strip()
    registry = Path(common) / "aikit-worktrees" / "claims.json"
    if not registry.exists():
        return
    row = read(registry).get(milestone)
    if not row or row["phase"] == "integrated":
        return
    checkout = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    require(row["phase"] == "integrating" and row["candidate"] == str(checkout.resolve()),
            "promote this worktree change only in the active integration candidate")
    base = subprocess.check_output(["git", "rev-parse", "--verify", row["target"] + "^{commit}"],
                                   text=True).strip()
    require(base == row["candidate_base"], "integration target advanced")


def promote(root, change, milestone, state):
    check_promotion_checkout(milestone)
    archive = inside(root, "archive/" + milestone)
    journal = state / "promoting.json"
    if not journal.exists():
        if archive.exists() and not change.exists():
            require((archive / "walk-result.json").exists(), "incomplete archive")
            return
        require(not archive.exists(), "archive already exists")
        record = approval(root, change)
        walk = read(state / "walk.json")
        result = read(state / "results" / (identifier(walk["id"]) + ".json"))
        require(result["status"] == "Passed" and result["approval"] == digest(record)
                and result["tree"] == build_id(result["ignore"]), "fresh passing acceptance required")
        require(result["captures"] == snapshot(Path(result["evidence"]), list(result["captures"])),
                "evidence changed")
        generated = inside(root, "README.md")
        require(not generated.exists() or generated.read_text().startswith("# Product journeys\n"),
                "existing README is not the generated index")
        base = documents(root / "capabilities")
        result["sequence"] = 1 + len(list((root / "archive").glob("*/walk-result.json")))
        write(journal, dict(record=record, result=result, base=base))
    pending = read(journal)
    record = pending["record"]
    overlay = record["proposal"]["overlay"]
    original = pending["base"]
    current = documents(root / "capabilities")
    require(all(current.get(k) in (original.get(k), overlay.get(k, original.get(k)))
                for k in current.keys() | original.keys()), "conflicting change during promotion")
    if change.exists():
        require(read(change / "approval.json") == record and documents(change / "capabilities") == overlay,
                "proposal changed during promotion")
        result = pending["result"]
        require(result["captures"] == snapshot(Path(result["evidence"]), list(result["captures"])),
                "evidence changed during promotion")
        # Keep a portable, compact record. Raw captures stay in ignored evidence.
        portable = dict(result, evidence=Path(result["evidence"]).name)
        portable["history"] = [{k: attempt[k] for k in ("id", "status", "tree")}
                               for file in sorted((state / "results").glob("*.json"))
                               for attempt in [read(file)] if attempt["approval"] == result["approval"]]
        write(inside(change, "walk-result.json"), portable)
        archive.parent.mkdir(parents=True, exist_ok=True)
        require(not archive.exists(), "archive collision")
        change.rename(archive)
    require(read(archive / "approval.json") == record and documents(archive / "capabilities") == overlay,
            "missing or changed archive")
    for cap, text in overlay.items():
        write(inside(root, f"capabilities/{cap}/spec.md"), text)
    write(inside(root, "README.md"), index(root))
    journal.unlink()


def main(argv):
    parser = argparse.ArgumentParser(prog="spec journeys")
    parser.add_argument("action", choices=["index", "preview", "approve", "verify", "walk", "status", "blocked", "promote"])
    parser.add_argument("milestone", nargs="?")
    parser.add_argument("--spec", default="spec")
    parser.add_argument("--decision", choices=["owner", "auto"])
    parser.add_argument("--reason")
    parser.add_argument("--tree-ignore", action="append", default=[])
    args = parser.parse_args(argv)
    try:
        root = inside(Path.cwd(), args.spec)
        if args.action == "index":
            sys.stdout.write(index(root))
            return 0
        m = identifier(args.milestone)
        change = inside(root, "changes/" + m)
        state = private_state(root, m)
        with lock(state.parent / "lock"):
            if args.action == "promote":
                promote(root, change, m, state)
            elif args.action in ("preview", "approve"):
                data = proposal(root, change)
                print(data["preview"])
                print(json.dumps(data["delta"]))
                print(json.dumps(brief({"proposal": data}), ensure_ascii=False, indent=2))
                if args.action == "approve":
                    require(args.decision, "explicit decision required")
                    require(not any("question" in row for row in data["selection"].values()), "open questions")
                    head = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], capture_output=True, text=True)
                    write(inside(change, "approval.json"), dict(proposal=data, decision=args.decision,
                          revision=head.stdout.strip() or None, removed=data["removed"], milestone=m))
            else:
                record = approval(root, change)
                path = state / "walk.json"
                if args.action == "walk":
                    request = dict(id=secrets.token_hex(12), approval=digest(record), ignore=args.tree_ignore,
                                   tree=build_id(args.tree_ignore))
                    write(path, request)
                    print(json.dumps(dict(walk_id=request["id"], journeys=brief(record)), ensure_ascii=False, indent=2))
                elif args.action == "status" or args.action == "blocked":
                    if not path.exists():
                        print("Not run")
                        return 0
                    request = read(path)
                    out = state / "results" / (identifier(request["id"]) + ".json")
                    if args.action == "blocked":
                        require(args.reason, "supply --reason")
                        require(not out.exists(), "closed walk, start a new round")
                        write(out, dict(request, status="Blocked", reason=args.reason))
                    if request["tree"] != build_id(request["ignore"]) or request["approval"] != digest(record):
                        print("Stale")
                    else:
                        status = "Not run"
                        if out.exists():
                            result = read(out)
                            status = result["status"]
                            if status == "Passed" and result["captures"] != snapshot(
                                    Path(result["evidence"]), list(result["captures"])):
                                status = "Stale"
                        print(status)
        return 0
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        print(f"[journeys] {exc}", file=sys.stderr)
        return 2
