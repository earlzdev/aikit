"""Integration tests with deterministic CLI doubles and real Git, check and review gates."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from controller_smoke import BIN, project

FAKE = r'''#!/usr/bin/env python3
import json, os, sys, time, uuid
from pathlib import Path
args = sys.argv
prompt = sys.stdin.read()
mode = os.environ.get("TEST_CASE")
if prompt.startswith("{"):
    task = json.loads(prompt)["task"]
    target = "access.py" if "access.py" in task else "guide.md"
    reply = json.dumps(dict(complexity="tiny", risk="low", reason="ok", confidence=.95,
                           paths=[target], checks=[]))
    if mode == "timeout":
        time.sleep(20)
    if mode == "corrupt":
        reply = "OK"
elif "VERDICT line" in prompt:
    if mode == "mutate":
        Path("guide.md").write_text("bad")
    if mode == "fix" and "first" in Path("access.py").read_text():
        reply = "|high|access.py:2|missing test|fix it|\nVERDICT: 0 critical, 1 high"
    else:
        reply = "VERDICT: CLEAN"
else:
    if "access.py" in prompt:
        if mode == "fix" and "Fix reviewer" in prompt:
            assert "resume" in args
            Path("access.py").write_text("admin = True # fixed")
        else:
            Path("access.py").write_text("admin = True # first")
    elif mode not in ("noop", "blocked"):
        Path("guide.md").write_text("Save your file.\n")
    reply = "BLOCKED: who may see the draft?" if mode == "blocked" else "Updated."
usage = dict(input_tokens=32, cached_input_tokens=10, output_tokens=5)
if "-p" in args:
    assert "--tools" in args and "Bash" not in args[args.index("--tools")+1]
    print(json.dumps(dict(session_id=str(uuid.uuid4()),result=reply,usage=usage)))
else:
    Path(args[args.index("-o")+1]).write_text(reply)
    print(json.dumps({"type":"thread.started","thread_id":str(uuid.uuid4())}))
    print(json.dumps({"type":"turn.completed","usage":usage}))
'''


class ControllerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base/"sample"
        self.root.mkdir()
        self.cfg = project(self.root)
        self.out = self.root/".acceptance/M1/controller"
        self.env = dict(os.environ, PATH=str(base)+":"+os.environ["PATH"])
        for name in ("codex", "claude"):
            script = base/name
            script.write_text(FAKE)
            script.chmod(0o755)
        self.plan = self.root/"PLAN.md"

    def prepare(self, **limits):
        self.cfg["adaptive"]["controller"].update(limits)
        (self.root/"aikit.yml").write_text(json.dumps(self.cfg))
        for args in (["add","."], ["-c","user.name=Test","-c","user.email=test@example.invalid",
                                    "commit","--allow-empty","-qm","fixture"]):
            subprocess.run(["git",*args],cwd=self.root,check=True)

    def invoke(self, *args, case="", runtime="codex", fail=False):
        result = subprocess.run([BIN/"autopilot","run","M1","--runtime",runtime,
                                 "--environment","fixture",*args], cwd=self.root, text=True,
                                capture_output=True,env=dict(self.env, TEST_CASE=case),timeout=35)
        self.assertEqual(result.returncode, 2 if fail else 0, (result.stderr,result.stdout))
        return json.loads((self.out/"progress.json").read_text())

    def test_light_once_and_replay(self):
        self.cfg["models"] = {"codex":{"low":"test-small"}}
        self.prepare()
        state = self.invoke()
        self.assertEqual(state["status"],"reviewed")
        self.assertEqual([c["role"] for c in state["calls"]],["classifier","implementer","reviewer"])
        self.assertEqual(state["calls"][0]["model"],"test-small")
        self.assertEqual(state["tokens"],111)
        self.assertEqual(self.invoke(),state)
        (self.root/"guide.md").write_text("changed")
        self.invoke(fail=True)

    def test_claude(self):
        state = self.invoke(runtime="claude")
        self.assertEqual(state["reviewed"],["M1.1"])
        self.assertEqual(state["calls"][0]["model"],"haiku")

    def test_split_pause_then_sensitive_fix(self):
        self.cfg["plan"] = {"path":"PLAN.md","milestones":"steps"}
        (self.root/"steps").mkdir()
        (self.root/"steps/M1.md").write_text(self.plan.read_text()+"### M1.2 — Edit access.py\n")
        self.plan.write_text("- → M1 — [M1](steps/M1.md)\n")
        self.cfg["adaptive"]["strict_paths"] = ["access.py"]
        self.cfg["checks"]["access"] = dict(paths=["access.py"], command="true")
        (self.root/"access.py").write_text("admin = False")
        self.prepare(max_calls=12)
        state = self.invoke("--pause-after","M1.1",case="fix")
        self.assertEqual(state["status"],"paused")
        state = self.invoke(case="fix")
        self.assertEqual(state["reviewed"],["M1.1","M1.2"])
        self.assertEqual(state["checks"],["access","full"])
        self.assertEqual(state["profile"],"strict")
        self.assertEqual(len([c for c in state["calls"] if c["role"]=="reviewer"]),3)

    def test_unapproved_spec_does_not_start(self):
        self.plan.write_text(self.plan.read_text().replace(" · approved 2026-12-22", ""))
        self.prepare()
        result = subprocess.run([BIN/"autopilot","run","M1","--runtime","codex","--environment","fixture"],
                                cwd=self.root, text=True, capture_output=True, env=self.env, timeout=35)
        self.assertEqual(result.returncode, 2)
        self.assertIn("not approved", result.stderr)
        self.assertFalse((self.out/"progress.json").exists())

    def test_invalid_classifier(self):
        state = self.invoke(case="corrupt",fail=True)
        self.assertEqual(len(state["calls"]),1)
        self.assertEqual(self.invoke(fail=True),state)

    def test_timeout_once(self):
        self.prepare(classifier_seconds=1)
        state = self.invoke(case="timeout",fail=True)
        self.assertIn("timed_out",state["reason"])
        self.assertEqual(len(state["calls"]),1)

    def test_token_limit(self):
        self.prepare(max_tokens=30)
        state = self.invoke(fail=True)
        self.assertIn("token budget",state["reason"])
        self.assertEqual(len(state["calls"]),1)

    def test_call_limit(self):
        self.prepare(max_calls=2)
        state = self.invoke(fail=True)
        self.assertIn("call budget",state["reason"])
        self.assertFalse((self.out/"M1.1/reviewed.json").exists())

    def test_check_failure(self):
        self.cfg["checks"]["docs"]["command"] = "grep -q fole guide.md"
        self.prepare(max_builds=1)
        state = self.invoke(fail=True)
        self.assertIn("build limit",state["reason"])
        self.assertEqual(state["reviewed"],[])

    def test_check_deadline(self):
        self.cfg["checks"]["docs"]["command"] = "sleep 15"
        self.prepare(seconds=3)
        state = self.invoke(fail=True)
        self.assertEqual(state["status"], "stopped")
        self.assertEqual(len(state["calls"]), 1)
        record = json.loads((self.out/"M1.1/baseline.json").read_text())
        self.assertEqual(record["results"][0]["exit"], 124)

    def test_frozen_standalone(self):
        self.cfg["spec"] = {"path":"spec"}
        self.prepare()
        task = self.root/".acceptance/task.txt"
        task.parent.mkdir()
        task.write_text("Correct the spelling typo in guide.md")
        subprocess.run([BIN/"spec","freeze","M1","--guard","PLAN.md"],cwd=self.root,check=True)
        result = self.invoke("--task",task)
        self.assertEqual(result["reviewed"],["M1"])
        (self.root/"PLAN.md").write_text("mutated")
        self.invoke("--task",task,fail=True)

    def test_builder_and_reviewer_are_sent_to_the_rules(self):
        self.prepare()
        result = self.invoke()
        for call in result["calls"]:
            if call["role"] != "classifier":
                self.assertIn("Behaviour, Technical design, Contracts and Risks sections in PLAN.md", Path(call["path"]).with_suffix(".txt").read_text())

    def test_builder_question_reaches_the_owner(self):
        self.prepare()
        result = self.invoke(case="blocked", fail=True)
        self.assertIn("who may see the draft?", result["reason"])
        self.assertNotIn("reviewer", [call["role"] for call in result["calls"]])

    def test_no_progress(self):
        self.assertIn("no progress",self.invoke(case="noop",fail=True)["reason"])

    def test_readonly_mutation(self):
        self.assertIn("read-only",self.invoke(case="mutate",fail=True)["reason"])
