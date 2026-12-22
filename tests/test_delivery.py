"""Public CLI contracts in disposable repositories. No model or credentials."""
import json
import os
from unittest.mock import patch
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "project"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        (self.root / ".gitignore").write_text(".acceptance/\n")
        self.plan = self.root / "PLAN.md"
        self.plan.write_text("## → M12 — Bonus · approved 2026-12-22\nCapabilities: bonus\n"
                             "## → M13 — Tasks · approved 2026-12-22\nCapabilities: tasks\n"
                             "## → M14 — Both · approved 2026-12-22\nDepends on: M12, M13\nCapabilities: tasks, bonus\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.root, text=True).strip()

    def cli(self, name, *args, rc=0, cwd=None):
        p = subprocess.run([ROOT / "bin" / name, *args], cwd=cwd or self.root, capture_output=True,
                           text=True, timeout=25)
        self.assertEqual(p.returncode, rc, (p.stdout, p.stderr))
        return p.stdout

    def wt(self, *args):
        return json.loads(self.cli("worktree", *args))


class Worktrees(Project):
    def test_manual_and_auto(self):
        (self.root / "dirty").write_text("preserve")
        row = self.wt("open", "M12")["workspace"]
        path = Path(row["path"])
        (path / "local").write_text("unfinished")
        self.assertEqual(self.wt("open", "M12")["workspace"], row)
        self.assertEqual(self.wt("schedule", "--parallel", "3")["eligible"], ["M13"])
        worker = self.base / "worker"
        worker.write_text('#!/bin/sh\necho "$1 $AIKIT_NAMESPACE" > run\n')
        worker.chmod(0o755)
        claims = self.wt("schedule", "--parallel", "3", "--worker", worker)["claims"]
        self.assertEqual(set(claims), {"M12", "M13"})
        self.assertEqual(claims["M13"]["phase"], "ready")
        self.assertTrue((Path(claims["M13"]["path"]) / "run").read_text().startswith("M13 aikit-"))
        self.assertEqual((path / "local").read_text(), "unfinished")
        self.assertEqual((self.root / "dirty").read_text(), "preserve")
        self.cli("worktree", "cleanup", "M12", rc=2)

    def test_runtime_launchers_isolate_final_answers_from_logs(self):
        for runtime in ("claude", "codex"):
            exe = self.base / runtime
            exe.write_text("""#!/usr/bin/env python3
import os, pathlib, sys
key = os.environ["AIKIT_MILESTONE"]
assert str(pathlib.Path.cwd()) == os.environ["AIKIT_WORKTREE"]
assert key in sys.argv[-1] and "Do not switch branches" in sys.argv[-1]
if pathlib.Path(sys.argv[0]).name == "codex":
    assert sys.argv[sys.argv.index("-C") + 1] == os.getcwd()
    pathlib.Path(sys.argv[sys.argv.index("-o") + 1]).write_text("AIKIT_READY")
    print("trailing diagnostics", file=sys.stderr)
else:
    assert "--plugin-dir" in sys.argv
    print("Owner approval required")
    print("AIKIT_READY", file=sys.stderr)
""")
            exe.chmod(0o755)
        with patch.dict(os.environ, {"PATH": str(self.base) + os.pathsep + os.environ["PATH"]}):
            first = self.wt("schedule", "--runtime", "claude")["claims"]
            self.assertEqual(first["M12"]["phase"], "paused")
            self.wt("resume", "M12")
            second = self.wt("schedule", "--runtime", "codex")["claims"]
            self.assertEqual(second["M12"]["phase"], "ready")
            self.assertNotEqual(first["M12"]["final"], second["M12"]["final"])

    def test_parallel_limit_and_interruption(self):
        self.plan.write_text("".join(f"## → M{i} — item · approved 2026-12-22\nCapabilities: cap{i}\n" for i in range(1, 6)))
        self.git("commit", "-qam", "independent items")
        manual = Path(self.wt("open", "M1")["workspace"]["path"])
        (manual / "keep").touch()
        worker = self.base / "wait"
        worker.write_text("#!/bin/sh\ntouch running\nsleep 30\ntouch late\n")
        worker.chmod(0o755)
        with subprocess.Popen([ROOT / "bin/worktree", "schedule", "--parallel", "3", "--worker", worker],
                              cwd=self.root) as controller:
            try:
                for _ in range(200):
                    if len(list(manual.parent.glob("*/running"))) == 3:
                        break
                    time.sleep(.025)
                self.assertEqual(len(list(manual.parent.glob("*/running"))), 3)
                self.assertFalse((manual.parent / "M5").exists())
            finally:
                controller.terminate()
                self.assertEqual(controller.wait(timeout=15), 130)
        claims = self.wt("status")["claims"]
        self.assertTrue((manual / "keep").exists())
        self.assertEqual(claims["M1"]["owner"], "manual")
        self.assertEqual(sum(r["phase"] == "paused" for r in claims.values()), 3)
        self.wt("resume", "M2")
        self.assertEqual(self.wt("schedule", "--parallel", "1")["eligible"], ["M2"])

    def test_moving_target_requires_new_candidate(self):
        path = Path(self.wt("open", "M12")["workspace"]["path"])
        self.git("commit", "--allow-empty", "-qm", "feature", cwd=path)
        old = self.wt("prepare", "M12")
        self.git("commit", "--allow-empty", "-qm", "new target")
        self.cli("worktree", "check-target", "M12", rc=2)
        self.cli("worktree", "prepare", "M12", rc=2)
        self.wt("pause", "M12")
        new = self.wt("prepare", "M12")
        self.assertNotEqual(old["candidate_base"], new["candidate_base"])
        self.assertTrue(Path(old["candidate"]).is_dir())

    def test_only_approved_specs_start(self):
        text = self.plan.read_text()
        for mark in ("", " · approved", " · not approved 2026-12-22", " · planned 2026-12-22"):
            self.plan.write_text(text.replace("M12 — Bonus · approved 2026-12-22", "M12 — Bonus" + mark))
            self.git("commit", "-qam", "spec " + mark)
            self.assertEqual(self.wt("schedule", "--parallel", "3")["eligible"], ["M13"])
            self.cli("worktree", "open", "M12", rc=2)
            self.cli("worktree", "approved", "M12", rc=2)
        self.assertIn("not approved", self.wt("status")["unclaimed"]["M12"])
        self.wt("approved", "M13")
        self.plan.write_text(text)
        self.git("commit", "-qam", "approve")
        self.assertEqual(self.wt("schedule", "--parallel", "3")["eligible"], ["M12", "M13"])

    def test_withdrawn_approval_stops_a_claimed_milestone(self):
        self.wt("open", "M12")
        self.wt("handoff", "M12", "--owner", "auto")
        self.assertIn("M12", self.wt("schedule", "--parallel", "3")["eligible"])
        self.plan.write_text(self.plan.read_text().replace("M12 — Bonus · approved 2026-12-22", "M12 — Bonus"))
        self.assertNotIn("M12", self.wt("schedule", "--parallel", "3")["eligible"])

    def test_specs_prepared_out_of_order(self):
        # M3 has no spec yet. M4 and M5 are ready; only M4 needs M3 first.
        self.plan.write_text("- ✅ M1 — old, no link\n- → M3 — later\n"
                             "- → M4 — a · [M4](parts/M4.md)\n- → M5 — b · [M5](parts/M5.md)\n")
        (self.root / "parts").mkdir()
        for key, dep in (("M4", "M3"), ("M5", "M1")):
            (self.root / f"parts/{key}.md").write_text(
                f"## → {key} — x · approved 2026-12-22\nDepends on: {dep}\nCapabilities: {key}\n")
        self.assertEqual(self.wt("schedule", "--parallel", "3", "--milestones", "parts")["eligible"], ["M5"])
        waiting = self.wt("status", "--milestones", "parts")["unclaimed"]
        self.assertEqual(waiting["M3"], "no spec yet")
        self.assertEqual(waiting["M4"], "waiting for M3")
        self.cli("worktree", "approved", "M3", "--milestones", "parts", rc=2)

    def test_split_plan_and_cycle(self):
        # M3 is in the long-term plan but has no spec yet, so it is not eligible.
        self.plan.write_text("- → M2 — фича [M2](parts/M2.md)\n- → M3 — потом\n")
        (self.root / "parts").mkdir()
        (self.root / "parts/M2.md").write_text("## → M2 — фича · утверждено 2026-12-22\n")
        self.assertEqual(self.wt("schedule", "--milestones", "parts")["eligible"], ["M2"])
        self.plan.write_text("## → M2\nDepends on: M2\n")
        self.cli("worktree", "schedule", rc=2)
        self.plan.write_text("## → M2\nDepends on: M42\n")
        self.cli("worktree", "schedule", rc=2)

    def test_claim_race_and_integration(self):
        procs = [subprocess.Popen([ROOT / "bin/worktree", "open", "M12"], cwd=self.root,
                                  stdout=subprocess.PIPE) for _ in range(2)]
        rows = [json.loads(p.communicate(timeout=10)[0])["workspace"] for p in procs]
        self.assertEqual(rows[0], rows[1])
        path = Path(rows[0]["path"])
        (path / "feature").write_text("A")
        self.git("add", "feature", cwd=path)
        self.git("commit", "-qm", "feature", cwd=path)
        candidate = Path(self.wt("prepare", "M12")["candidate"])
        self.assertFalse((self.root / "feature").exists())
        self.cli("worktree", "confirm", "M12", rc=2)
        candidate_plan = candidate / "PLAN.md"
        candidate_plan.write_text(candidate_plan.read_text().replace("→ M12", "✅ M12"))
        self.git("add", "PLAN.md", cwd=candidate)
        self.git("commit", "-qm", "tested", cwd=candidate)
        self.cli("worktree", "confirm", "M12", rc=2)
        self.cli("worktree", "check-target", "M12", rc=2)
        report = self.base / "combined.md"
        report.write_text("VERDICT: CLEAN")
        ledger = self.base / "combined.json"
        current = self.git("rev-parse", "HEAD", cwd=candidate)
        review = ["review", report, "--ledger", ledger, "--cap", "2", "--round", "1", "--expect-commit"]
        self.cli("verdict", *review, self.git("rev-parse", "HEAD", cwd=path), cwd=candidate, rc=2)
        self.cli("verdict", *review, current, cwd=candidate)
        self.wt("check-target", "M12", "--review-ledger", ledger)
        self.git("merge", "--ff-only", self.git("rev-parse", "HEAD", cwd=candidate))
        self.assertEqual(self.wt("confirm", "M12")["phase"], "integrated")
        self.assertTrue(self.wt("status")["claims"]["M12"]["done"])
        self.assertIn("M13", self.wt("status")["unclaimed"]["M14"])
        (path / ".acceptance").mkdir()
        (path / ".acceptance/capture").touch()
        self.cli("worktree", "cleanup", "M12", rc=2)


class Delivery(Project):
    def setUp(self):
        super().setUp()
        self.spec = self.root / "spec"
        shutil.copytree(ROOT / "docs/examples/behavior", self.spec)
        self.change = self.spec / "changes/M12"
        self.doc = self.change / "capabilities/bonus-time/spec.md"
        self.doc.parent.mkdir(parents=True)
        self.original = self.spec / "capabilities/bonus-time/spec.md"
        self.doc.write_text(self.original.read_text().replace("Repeat approval", "Retry approval"))

    def journeys(self, action, *args, **kw):
        return self.cli("spec", "journeys", action, "M12", *args, **kw)

    def test_index_validation_and_approval(self):
        self.assertEqual(self.cli("spec", "journeys", "index"), (self.spec / "README.md").read_text())
        self.assertIn("renamed", self.journeys("preview"))
        self.journeys("verify", rc=2)
        self.journeys("approve", "--decision", "owner")
        self.journeys("verify")
        self.assertEqual(self.journeys("status").strip(), "Not run")
        self.assertIn("Repeat approval", self.original.read_text())
        self.doc.write_text(self.doc.read_text().replace("Retry", "Again"))
        self.journeys("verify", rc=2)
        self.doc.write_text(self.doc.read_text().replace("J-2", "J-1"))
        self.journeys("preview", rc=2)

    def test_shell_freeze_and_review(self):
        self.cli("spec", "freeze", "M12", "--guard", "spec/capabilities")
        token = self.cli("spec", "verify-freeze").strip()
        self.original.write_text("wrong")
        self.cli("spec", "verify-freeze", "--expect", token, rc=2)
        self.cli("spec", "freeze", "M12", "--guard", "spec/capabilities", rc=2)
        args = ["review", "report", "--ledger", "ledger.json", "--cap", "3", "--round"]
        path = self.root / "report"
        path.write_text("VERDICT: CLEAN\nmore")
        self.cli("verdict", *args, "1", rc=2)
        path.write_text("| High | example:1 | missing | repair |\nVERDICT: CLEAN")
        self.cli("verdict", *args, "1", rc=2)
        path.write_text(path.read_text().replace("CLEAN", "0 critical, 1 high"))
        self.cli("verdict", *args, "1", rc=1)
        self.assertIn("disagreement", self.cli("verdict", *args, "2", rc=2))
        path.write_text("VERDICT: CLEAN")
        self.cli("verdict", *args, "3", rc=2)

    def test_rule_coverage_and_removals(self):
        flags = ["--journeys", "spec", "--change", "M12", "--prefix", "BT", "--tests", "rules.txt"]
        self.cli("spec", "check", "--mode", "draft", *flags)
        self.journeys("approve", "--decision", "auto")
        self.cli("spec", "check", "--mode", "final", *flags, rc=1)
        (self.root / "rules.txt").write_text("BT-3 and BT-4")
        self.cli("spec", "check", "--mode", "final", *flags)
        self.doc.write_text(self.doc.read_text().split("## J-2")[0])
        self.journeys("preview", rc=2)
        (self.change / "removals.md").write_text(
            "# Removed\n## J-2 No retry\nGiven: Already approved\nWhen: I return\nThen: Retry is absent\n")
        self.assertIn("removed", self.journeys("preview"))
        self.journeys("verify", rc=2)

    def test_worktree_requires_promotion_in_the_candidate(self):
        self.journeys("approve", "--decision", "owner")
        row = self.wt("open", "M12")["workspace"]
        feature = Path(row["path"])
        shutil.copytree(self.spec, feature / "spec")
        self.git("add", "spec", cwd=feature)
        self.git("commit", "-qm", "approved change", cwd=feature)
        self.journeys("promote", cwd=feature, rc=2)
        candidate = Path(self.wt("prepare", "M12")["candidate"])
        walk = json.loads(self.journeys("walk", cwd=candidate))
        tree = self.cli("verdict", "tree", cwd=candidate).strip()
        report = json.loads(self.cli("verdict", "template", "M12"))
        report["walk_id"] = walk["walk_id"]
        report["checklist"] = [dict(item=item, passed=True, evidence=["screen:product.txt"])
                               for j in walk["journeys"] for item in j["checklist"]]
        evidence = candidate / ".acceptance/M12"
        evidence.mkdir(parents=True)
        (evidence / "product.txt").write_text("20 minutes after retry")
        (evidence / "verdict.json").write_text(json.dumps(report))
        self.cli("verdict", "gate", "M12", "--journeys", "spec", "--no-db", "--expect-tree", tree,
                 cwd=candidate)
        self.journeys("promote", cwd=candidate)
        self.git("add", "spec", cwd=candidate)
        self.git("commit", "-qm", "candidate", cwd=candidate)
        ledger = self.base / "integration.json"
        report_file = self.base / "review.md"
        report_file.write_text("VERDICT: CLEAN")
        self.cli("verdict", "review", report_file, "--cap", "2", "--round", "1", "--ledger", ledger,
                 "--expect-commit", self.git("rev-parse", "HEAD", cwd=candidate), cwd=candidate)
        self.wt("check-target", "M12", "--review-ledger", ledger)
        self.assertIn("Repeat approval", self.original.read_text())
        self.assertIn("Retry approval", (candidate / "spec/capabilities/bonus-time/spec.md").read_text())

    def test_two_parent_walk_against_disposable_product(self):
        self.journeys("approve", "--decision", "owner")
        tree = self.cli("verdict", "tree").strip()
        evidence = self.root / ".acceptance/M12"
        evidence.mkdir(parents=True)
        actions = "open A\nopen B\napprove A\nbalance child\napprove B\nopen A\nopen B\nbalance child\n"
        for flags, status in [(["--single-parent"], "Blocked"), (["--double-credit"], "Failed"), ([], "Passed")]:
            walk = json.loads(self.journeys("walk"))
            transcript = subprocess.check_output([sys.executable, ROOT / "tests/fixtures/bonus.py", *flags],
                                                  text=True, input=actions, cwd=self.root)
            events = list(map(json.loads, transcript.splitlines()))
            if "error" in events[1]:
                self.journeys("blocked", "--reason", events[1]["error"])
            else:
                checks = {"J-1": [events[3]["minutes"] == 20, events[2]["status"] == "Approved"],
                          "J-2": [all(e["status"] == "Approved" for e in events[5:7]), events[7]["minutes"] == 20]}
                capture = status + ".txt"
                (evidence / capture).write_text(transcript)
                report = json.loads(self.cli("verdict", "template", "M12"))
                report["walk_id"] = walk["walk_id"]
                report["checklist"] = [
                    dict(item=label, passed=checks[j["id"]][i], evidence=["screen:" + capture])
                    for j in walk["journeys"] for i, label in enumerate(j["checklist"])]
                (evidence / "verdict.json").write_text(json.dumps(report))
                self.cli("verdict", "gate", "M12", "--journeys", "spec", "--no-db", "--expect-tree", tree,
                         rc=0 if status == "Passed" else 1)
            self.assertEqual(self.journeys("status").strip(), status)
        self.journeys("promote")
        result = json.loads((self.spec / "archive/M12/walk-result.json").read_text())
        self.assertEqual({row["status"] for row in result["history"]}, {"Passed", "Failed", "Blocked"})

    def test_walk_and_promote(self):
        self.journeys("approve", "--decision", "owner")
        data = json.loads(self.journeys("walk"))
        self.assertEqual(len(data["journeys"]), 2)
        self.assertNotIn(".c4", str(data))
        self.journeys("blocked", "--reason", "missing parent")
        self.assertEqual(self.journeys("status").strip(), "Blocked")
        data = json.loads(self.journeys("walk"))
        tree = self.cli("verdict", "tree").strip()
        args = ["gate", "M12", "--journeys", "spec", "--expect-tree", tree, "--no-db"]
        evidence = self.root / ".acceptance/M12"
        evidence.mkdir(parents=True)
        report = json.loads(self.cli("verdict", "template", "M12"))
        report["walk_id"] = data["walk_id"]
        items = [dict(item=item, passed=True, evidence=["screen:seen.txt"])
                 for j in data["journeys"] for item in j["checklist"]]
        (evidence / "seen.txt").write_text("balance 20")
        def submit(rows, rc):
            report["checklist"] = rows
            (evidence / "verdict.json").write_text(json.dumps(report))
            self.cli("verdict", *args, rc=rc)
        submit(items[:-1], 1)
        submit(items + items[:1], 1)
        submit([dict(items[0], passed=False), *items[1:]], 1)
        self.journeys("promote", rc=2)
        submit(items, 1)
        data = json.loads(self.journeys("walk"))
        report["walk_id"] = data["walk_id"]
        submit(items, 0)
        self.assertEqual(self.journeys("status").strip(), "Passed")
        (evidence / "seen.txt").write_text("different")
        self.assertEqual(self.journeys("status").strip(), "Stale")
        self.journeys("promote", rc=2)
        (evidence / "seen.txt").write_text("balance 20")
        (self.root / "extra").touch()
        self.journeys("promote", rc=2)
        (self.root / "extra").unlink()
        self.journeys("promote")
        self.journeys("promote")
        self.assertIn("Retry approval", self.original.read_text())
        self.assertIn("Passed", (self.spec / "README.md").read_text())
        self.assertEqual(self.cli("spec", "journeys", "index"), (self.spec / "README.md").read_text())
