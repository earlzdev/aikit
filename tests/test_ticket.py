"""bin/ticket: one ticket, several repositories, nothing of the pipeline in them."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"
SPEC = "# AB-12 — Gifts · planned 2026-12-22{mark}\n\nWhy.\n\n### 1 — app: move points ✅\n### 2 — sdk: limit\n"


class Ticket(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "aikit.yml").write_text(json.dumps({
            "workspace": {"ticket": "AB-[0-9]+", "task": "tasks/{name}", "code": "wt/{name}"},
            "repos": {r: {"base": "main", "verify": "true"} for r in ("app", "sdk")}}))
        self.task = self.root / "tasks/AB-12-gifts"
        self.task.mkdir(parents=True)
        for repo in ("app", "sdk"):
            path = self.code(repo)
            path.mkdir(parents=True)
            self.git(repo, "init", "-q", "-b", "main")
            self.git(repo, "config", "user.name", "Test")
            self.git(repo, "config", "user.email", "test@example.invalid")
            (path / "a.txt").write_text("a\n")
            self.commit(repo, "base")
            self.git(repo, "checkout", "-qb", "AB-12")

    def code(self, repo):
        return self.root / "wt/AB-12-gifts" / repo

    def git(self, repo, *args):
        return subprocess.check_output(["git", *args], cwd=self.code(repo), text=True).strip()

    def commit(self, repo, message):
        self.git(repo, "add", "-A")
        self.git(repo, "-c", "commit.gpgsign=false", "commit", "-qm", message)

    def run_ticket(self, *args, rc=0, cwd=None):
        p = subprocess.run([BIN / "ticket", *args], cwd=cwd or self.code("app"), text=True, capture_output=True)
        self.assertEqual(p.returncode, rc, (p.stdout, p.stderr))
        return p.stdout if rc == 0 else p.stderr

    def spec(self, mark=""):
        (self.task / "SPEC.md").write_text(SPEC.format(mark=mark))

    def test_status_from_inside_a_checkout(self):
        self.spec()
        for ticket in ("AB-12", "AB-12-gifts"):
            state = json.loads(self.run_ticket("status", ticket))
            self.assertEqual(state["task"], str(self.task))
            self.assertEqual(list(state["repos"]), ["app", "sdk"])
            self.assertEqual(state["repos"]["sdk"]["branch"], "AB-12")
            self.assertEqual([(s["step"], s["done"]) for s in state["steps"]], [("1", True), ("2", False)])
            self.assertFalse(state["approved"])

    def test_new_ticket_is_not_an_error_but_a_similar_number_is_not_it(self):
        state = json.loads(self.run_ticket("status", "AB-1", cwd=self.root))
        self.assertIsNone(state["name"])
        self.run_ticket("status", "XY-1", rc=2)

    def test_two_tasks_of_one_ticket_need_the_full_name(self):
        (self.root / "tasks/AB-12-second").mkdir()
        self.assertIn("AB-12-second", self.run_ticket("status", "AB-12", rc=2))
        self.run_ticket("status", "AB-12-gifts")

    def test_only_an_approved_spec_starts(self):
        self.assertIn("no SPEC.md", self.run_ticket("approved", "AB-12", rc=2))
        self.spec()
        self.assertIn("not approved", self.run_ticket("approved", "AB-12", rc=2))
        self.spec(" · approved 2026-12-22")
        self.run_ticket("approved", "AB-12")
        self.spec(" · утверждено 2026-12-22")
        self.run_ticket("approved", "AB-12")

    def test_fingerprint_covers_every_repository(self):
        before = self.run_ticket("tree", "AB-12").strip()
        self.run_ticket("tree", "AB-12", "--expect", before)
        (self.task / "shot.png").write_text("evidence is not code")
        self.run_ticket("tree", "AB-12", "--expect", before)
        (self.code("sdk") / "a.txt").write_text("b\n")
        self.assertIn("sdk", self.run_ticket("tree", "AB-12", "--expect", before, rc=2))

    def test_pipeline_traces_do_not_reach_the_code(self):
        (self.code("app") / "b.txt").write_text("feature\n")
        self.commit("app", "AB-12: gifts")
        self.run_ticket("clean", "AB-12")
        for name, text in (("SPEC.md", "x"), (".acceptance/a.png", "x"), ("c.txt", "// see aikit notes\n")):
            path = self.code("sdk") / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(text)
            self.assertIn(name, self.run_ticket("clean", "AB-12", rc=2))
            path.unlink()
        self.git("sdk", "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "step-loop: phase 1 complete")
        self.assertIn("commit message", self.run_ticket("clean", "AB-12", rc=2))

    def test_a_checkout_the_config_does_not_name_is_read_only(self):
        path = self.root / "wt/AB-12-gifts/other"
        path.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=path, check=True)
        state = json.loads(self.run_ticket("status", "AB-12"))
        self.assertEqual((list(state["repos"]), list(state["read_only"])), (["app", "sdk"], ["other"]))
        before = self.run_ticket("tree", "AB-12").strip()
        (path / "x").write_text("x")
        self.assertIn("other", self.run_ticket("tree", "AB-12", "--expect", before, rc=2))


if __name__ == "__main__":
    unittest.main()
