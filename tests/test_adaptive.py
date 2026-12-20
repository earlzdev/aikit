"""Offline workflow tests in temporary Git projects, including adversarial advice."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from adaptive_smoke import BIN, fixture


class Adaptive(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        fixture(self.root)
        self.policy = self.root/"aikit.yml"
        self.cfg = json.loads(self.policy.read_text())
        self.run_dir = self.root/".acceptance/M1/S1"
        self.output = self.root/".acceptance/advice.json"
        self.flags = ["--run", self.run_dir]
        self.env = ["--environment", "fixture-v1"]
        self.advice()

    def advice(self, **kw):
        doc = dict(complexity="tiny", confidence=.97, risk="low", reason="small",
                   paths=["help.md"], checks=[])
        doc.update(kw)
        self.output.write_text(json.dumps(doc))

    def command(self, tool, *args, rc=0):
        p = subprocess.run([BIN/tool, *args], cwd=self.root, text=True, capture_output=True, timeout=20)
        self.assertEqual(p.returncode, rc, (p.stdout, p.stderr))
        return json.loads(p.stdout) if p.stdout.strip() else {}

    def plan(self, *args, rc=0):
        self.policy.write_text(json.dumps(self.cfg))
        return self.command("adaptive", "plan", *self.flags, "--advice", self.output, *args, rc=rc)

    def verify(self, *args, rc=0):
        return self.command("adaptive", "verify", *self.flags, "--advice", self.output, *self.env, *args, rc=rc)

    def test_docs_cache_and_gate(self):
        self.assertEqual(self.plan()["rounds"], 1)
        (self.root/"help.md").write_text("file")
        self.assertFalse(self.verify()["results"][0]["cached"])
        self.assertTrue(self.verify()["results"][0]["cached"])
        result = self.verify("--fresh")
        self.assertFalse(result["results"][0]["cached"])
        self.assertEqual(result["plan"]["checks"], ["docs"])
        self.command("adaptive", "gate", *self.flags, *self.env)
        report = self.root/".acceptance/review.txt"
        report.write_text("VERDICT: CLEAN")
        args = ["review", report, "--ledger", self.run_dir/"ledger.json", "--round", "1",
                "--cap", "1", "--adaptive", self.run_dir, *self.env]
        self.command("verdict", *args)
        Path(result["results"][0]["log"]).write_text("tampered")
        self.command("verdict", *args, rc=2)
        self.assertFalse(self.verify()["results"][0]["cached"])
        self.env[-1] = "fixture-v2"
        self.assertFalse(self.verify()["results"][0]["cached"])
        (self.root/"help.md").write_text("file changed")
        self.command("verdict", *args, rc=2)
        self.assertFalse(self.verify()["results"][0]["cached"])

    def test_baseline_cannot_approve_a_change(self):
        self.cfg["checks"]["docs"]["command"] = "test ! -e .acceptance/fail"
        self.plan()
        args = ["baseline", *self.flags, *self.env]
        fault = self.root/".acceptance/fail"
        fault.touch()
        self.command("adaptive", *args, rc=1)
        (self.root/"help.md").write_text("file")
        self.verify(rc=2)
        (self.root/"help.md").write_text("Save your fole.\n")
        fault.unlink()
        self.command("adaptive", *args)
        self.command("adaptive", "gate", *self.flags, *self.env, rc=2)
        (self.root/"help.md").write_text("file")
        self.command("adaptive", *args, rc=2)
        self.assertFalse(self.verify()["results"][0]["cached"])

    def test_fresh_failure_invalidates_cache(self):
        self.cfg["checks"]["docs"]["command"] = "test ! -e .acceptance/fail"
        self.plan()
        (self.root/"help.md").write_text("file")
        result = self.verify()["results"][0]
        cache = self.run_dir.parent/".check-cache"/(result["key"] + ".json")
        self.assertTrue(cache.exists())
        (self.root/".acceptance/fail").touch()
        self.verify("--fresh", rc=1)
        self.assertFalse(cache.exists())
        self.command("adaptive", "gate", *self.flags, *self.env, rc=2)

    def test_one_line_permission_and_lying_classifier(self):
        self.advice(paths=["access.py"])
        self.assertEqual(self.plan()["profile"], "standard")
        (self.root/"access.py").write_text("def can_edit(owner, admin): return owner or admin\n")
        result = self.verify()
        self.assertEqual(result["plan"]["profile"], "strict")
        self.assertEqual(set(result["plan"]["checks"]), {"access", "full"})

    def test_unknown_check_and_policy_drift(self):
        self.advice(checks=["touch INJECTED"])
        self.plan(rc=2)
        self.assertFalse((self.root/"INJECTED").exists())
        self.advice()
        self.plan()
        self.cfg["checks"]["docs"]["command"] = "touch INJECTED"
        self.policy.write_text(json.dumps(self.cfg))
        self.verify(rc=2)
        self.assertFalse((self.root/"INJECTED").exists())

    def test_failed_checks_escalate_and_never_downgrade(self):
        self.plan()
        (self.root/"help.md").write_text("wrong")
        self.assertEqual(self.verify(rc=1)["status"], "failed")
        self.command("adaptive", "gate", *self.flags, *self.env, rc=2)
        (self.root/"help.md").write_text("file")
        retry = self.verify(rc=1)
        self.assertIn("full", retry["plan"]["checks"])
        self.assertIn("previous check failed", retry["plan"]["escalations"])

    def test_unknown_path_and_confidence(self):
        self.advice(confidence=.4)
        self.assertEqual(self.plan()["profile"], "strict")
        (self.root/"notes.md").touch()
        result = self.verify(rc=1)
        self.assertIn("scope expanded", result["plan"]["escalations"])
        self.assertIn("unmapped path", result["plan"]["escalations"])

    def test_context_batch_and_unchanged_baseline(self):
        extra = self.output.with_name("second.json")
        extra.write_text(self.output.read_text())
        self.plan("--steps", "M1.1", "M1.2", "--advice", extra)
        self.plan(rc=2)
        self.command("adaptive", "expand", *self.flags, "--tokens", "300", "--role", "reviewer",
                     "--reason", "check linked content")
        (self.root/"help.md").write_text("a file")
        self.assertEqual(self.verify()["plan"]["context"]["reviewer"], 12300)
        data = self.command("stats", "M1", "--json")
        self.assertEqual(data["steps"]["S1"]["steps"], ["M1.1", "M1.2"])
        self.assertEqual(data["expansions"][0]["tokens"], 300)

    def test_dependencies_parallelism_and_mandatory(self):
        self.cfg["adaptive"].update(mandatory=["lint"], capabilities={
            "help": {"paths":["help.md"], "risk":"low"},
            "search": {"paths":["search/**"], "depends_on":["help"], "risk":"low"}})
        self.cfg["checks"]["docs"].update(capabilities=["help"], parallel=True,
                                          command="sleep .25")
        self.cfg["checks"]["lint"] = dict(parallel=True, command="sleep .25")
        self.cfg["checks"]["search"] = dict(capabilities=["search"], needs=["docs"], command="true")
        self.plan()
        (self.root/"help.md").write_text("file")
        result = self.verify("--jobs", "2")
        docs, lint, search = result["results"]
        self.assertEqual([x["name"] for x in result["results"]], ["docs", "lint", "search"])
        self.assertLess(lint["started"], docs["finished"])
        self.assertGreaterEqual(search["started"], docs["finished"])

    def test_dependency_cycle(self):
        self.cfg["checks"]["docs"]["needs"] = ["docs"]
        self.plan(rc=2)

    def test_source_mutation_blocks_passing_check(self):
        self.cfg["checks"]["docs"]["command"] = "touch side-effect"
        self.plan()
        (self.root/"help.md").write_text("file")
        self.assertFalse(self.verify(rc=1)["stable"])

    def test_profiler_counts_resumes_once_and_merges_time(self):
        for name, start, end, tokens in [("build", 1, 5, 800), ("fix", 4, 8, 1200)]:
            p = self.run_dir/name
            p.mkdir(parents=True)
            (p/"state.json").write_text(json.dumps(dict(role="implementer", started=start,
                                                       finished=end, session_id="shared")))
            usage = dict(input_tokens=tokens, cached_input_tokens=tokens-200,
                         output_tokens=50, reasoning_output_tokens=10)
            (p/"events.jsonl").write_text(json.dumps(dict(type="turn.completed", usage=usage)))
        data = self.command("stats", "M1", "--json")
        self.assertEqual(data["totals"]["input_tokens"], 1200)
        self.assertEqual(data["totals"]["uncached_input_tokens"], 200)
        self.assertEqual(data["totals"]["calls"], 2)
        self.assertEqual(data["active_seconds"], 7)

    def test_typo_shortcut_and_milestone_close(self):
        self.plan("--steps", "M1.1")
        (self.root/"help.md").write_text("Save your file.\n")
        self.assertTrue(self.command("adaptive", "scope", *self.flags)["reuse_forecast"])
        result = self.command("adaptive", "verify", *self.flags, "--reuse-forecast", *self.env)
        args = ["close", "--runs", self.run_dir, "--steps", "M1.1", *self.env]
        self.command("adaptive", *args, rc=2)
        report = self.root/".acceptance/review.txt"
        report.write_text("VERDICT: CLEAN")
        self.command("verdict", "review", report, "--ledger", self.run_dir/"ledger.json", "--round", "1",
                     "--cap", "1", "--adaptive", self.run_dir, *self.env)
        self.command("adaptive", *args)
        log = Path(result["results"][0]["log"])
        original = log.read_bytes()
        log.write_text("changed")
        self.command("adaptive", *args, rc=2)
        log.write_bytes(original)
        (self.root/"help.md").write_text("Save your file. Extra functionality\n")
        self.command("adaptive", "verify", *self.flags, "--reuse-forecast", *self.env, rc=2)
        self.command("adaptive", *args, rc=2)

    def test_broker_milestone_filter(self):
        for step in ("M1.2", "M10.1"):
            folder = self.root/".acceptance/codex-roles"/step
            folder.mkdir(parents=True)
            (folder/"state.json").write_text(json.dumps(dict(role="classifier", step=step,
                started=1, finished=2, usage=dict(input_tokens=42, cached_input_tokens=20))))
        data = self.command("stats", "M1", "--json")
        self.assertEqual(data["totals"]["calls"], 1)
        self.assertEqual(data["by_step"]["M1.2"]["input_tokens"], 42)
