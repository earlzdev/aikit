"""Tests for the spec check and the spec freeze.

WHAT: unit tests for `bin/spec` — reading a LikeC4 export, reading an OpenAPI
      contract without a YAML library, finding rule IDs in test names, the
      draft/final difference, and the PreToolUse freeze hook.
WHY:  the owner reads diagrams instead of code on the strength of this check.
      A check that passes a drifted diagram is worse than none: it turns
      fiction into something read with confidence.
HOW:  `python3 -m unittest discover -s tests` from the repo root. Stdlib only;
      LikeC4 itself is not needed — the tests hand the check an export.
"""

import importlib.machinery
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
_loader = importlib.machinery.SourceFileLoader("aikit_spec", str(ROOT / "bin" / "spec"))
_spec = importlib.util.spec_from_loader("aikit_spec", _loader)
s = importlib.util.module_from_spec(_spec)
sys.modules["aikit_spec"] = s
_loader.exec_module(s)


def export(steps, elements=None, title="J-1. Kid earns minutes"):
    """A minimal `likec4 export json`: one dynamic view plus elements."""
    return {
        "elements": elements
        or {
            "screenTime.backend": {"kind": "container", "metadata": {"path": "src/backend"}},
        },
        "views": {
            "j1": {
                "_type": "dynamic",
                "title": title,
                "description": {"md": ""},
                "edges": [
                    {"id": f"step-{i:02}", "label": lbl, "notes": {"md": notes} if notes else None, "color": color}
                    for i, (lbl, notes, color) in enumerate(steps, 1)
                ],
            },
            "index": {"_type": "element"},
        },
    }


YAML_CONTRACT = """\
openapi: 3.0.0
info:
  title: x
paths:
  /tasks:
    post:
      summary: create
    get:
      summary: list
  "/tasks/{taskId}/done":
    parameters: []
    post:
      responses:
        "200":
          description: ok
  /me/:
    get: {}
components:
  schemas:
    /notapath:
      get: {}
"""


class Tree:
    """A temporary project directory with files in it."""

    def __init__(self, files):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        for rel, text in files.items():
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, "utf-8")

    def close(self):
        self._tmp.cleanup()


def run_check(model_data, files, mode, contract="contract.yaml", prefixes=("BT",), strict=False):
    tree = Tree(files)
    try:
        rx = s.rule_re(prefixes)
        return s.check(
            s.parse_model(model_data) if model_data is not None else None,
            mode=mode,
            root=tree.root,
            contract=s.load_contract(str(tree.root / contract)) if contract else None,
            tests=s.rules_in_tests(tree.root, ["tests/**/*.test.ts"], rx),
            rx=rx,
            strict=strict,
        )
    finally:
        tree.close()


GOOD_FILES = {
    "contract.yaml": YAML_CONTRACT,
    "src/backend/app.ts": "",
    "tests/backend/tasks.test.ts": 'test("BT-1: done → status done", () => {})\n'
    'test("BT-2: second done → no change", () => {})\n',
}

GOOD_STEPS = [
    ("taps Done", None, "gray"),
    ("POST /tasks/{id}/done", "**BT-1.** status → done. **BT-2.** second tap changes nothing.", "gray"),
    ("POST /tasks · creates", None, "gray"),
    ("GET /tasks", None, "gray"),
    ("GET /me", None, "gray"),
]


class TestModel(unittest.TestCase):
    def test_only_dynamic_views_become_steps(self):
        m = s.parse_model(export(GOOD_STEPS))
        self.assertEqual({st.view for st in m.steps}, {"j1"})
        self.assertEqual(len(m.steps), 5)

    def test_metadata_path_as_string_or_list(self):
        m = s.parse_model(
            export([], elements={"a": {"kind": "container", "metadata": {"path": ["x", "y"]}},
                                 "b": {"kind": "container", "metadata": {"path": "z"}}})
        )
        self.assertEqual(m.elements["a"][1], ["x", "y"])
        self.assertEqual(m.elements["b"][1], ["z"])

    def test_not_an_export_is_an_input_error(self):
        with self.assertRaises(s.SpecError):
            s.parse_model({"nope": 1})


class TestContract(unittest.TestCase):
    def test_yaml_paths_without_a_yaml_library(self):
        tree = Tree({"c.yaml": YAML_CONTRACT})
        try:
            found = s.load_contract(str(tree.root / "c.yaml"))
        finally:
            tree.close()
        self.assertEqual(found, {"POST /tasks", "GET /tasks", "POST /tasks/{}/done", "GET /me"})

    def test_json_contract(self):
        tree = Tree({"c.json": json.dumps({"paths": {"/a/{id}": {"get": {}, "parameters": []}}})})
        try:
            self.assertEqual(s.load_contract(str(tree.root / "c.json")), {"GET /a/{}"})
        finally:
            tree.close()

    def test_normalize_parameter_styles_and_trailing_slash(self):
        self.assertEqual(s.normalize("post", "/tasks/{taskId}/done/"), "POST /tasks/{}/done")
        self.assertEqual(s.normalize("POST", "/tasks/:id/done?x=1"), "POST /tasks/{}/done")
        self.assertEqual(s.normalize("GET", "/"), "GET /")


class TestFinal(unittest.TestCase):
    def test_true_diagrams_pass(self):
        r = run_check(export(GOOD_STEPS), GOOD_FILES, s.FINAL)
        self.assertEqual(r.errors, [])

    def test_endpoint_missing_from_contract_fails(self):
        steps = GOOD_STEPS + [("POST /tasks/{id}/approve", None, "gray")]
        r = run_check(export(steps), GOOD_FILES, s.FINAL)
        self.assertTrue(any("/tasks/{id}/approve" in e for e in r.errors))

    def test_rule_without_test_fails(self):
        steps = GOOD_STEPS + [("POST /tasks", "BT-3: balance grows", "gray")]
        r = run_check(export(steps), GOOD_FILES, s.FINAL)
        self.assertTrue(any("BT-3" in e for e in r.errors))

    def test_bt1_test_does_not_cover_bt10(self):
        steps = GOOD_STEPS + [("POST /tasks", "BT-10: something", "gray")]
        r = run_check(export(steps), GOOD_FILES, s.FINAL)
        self.assertTrue(any("BT-10" in e for e in r.errors))

    def test_rule_cited_in_view_title_counts(self):
        r = run_check(export(GOOD_STEPS, title="J-1 · BT-7"), GOOD_FILES, s.FINAL)
        self.assertTrue(any("BT-7" in e for e in r.errors))

    def test_missing_metadata_path_fails(self):
        files = dict(GOOD_FILES)
        del files["src/backend/app.ts"]
        r = run_check(export(GOOD_STEPS), files, s.FINAL)
        self.assertTrue(any("src/backend" in e for e in r.errors))

    def test_uncovered_endpoint_is_a_warning_not_an_error(self):
        steps = [st for st in GOOD_STEPS if st[0] != "GET /me"]
        r = run_check(export(steps), GOOD_FILES, s.FINAL)
        self.assertEqual(r.errors, [])
        self.assertTrue(any("GET /me" in w for w in r.warnings))

    def test_open_question_warns_and_fails_only_when_strict(self):
        steps = GOOD_STEPS + [("❓ Q-3. What happens offline?", None, "red")]
        self.assertEqual(run_check(export(steps), GOOD_FILES, s.FINAL).errors, [])
        r = run_check(export(steps), GOOD_FILES, s.FINAL, strict=True)
        self.assertTrue(any("Q-3" in e for e in r.errors))

    def test_container_without_path_warns(self):
        el = {"screenTime.backend": {"kind": "container", "metadata": {"path": "src/backend"}},
              "screenTime.kidApp": {"kind": "container"}}
        r = run_check(export(GOOD_STEPS, elements=el), GOOD_FILES, s.FINAL)
        self.assertTrue(any("kidApp" in w for w in r.warnings))

    def test_no_diagrams_checks_only_the_contract(self):
        r = run_check(None, GOOD_FILES, s.FINAL)
        self.assertEqual(r.errors, [])


class TestDraft(unittest.TestCase):
    def test_planned_endpoint_rule_and_container_do_not_fail_a_draft(self):
        steps = GOOD_STEPS + [("POST /tasks/{id}/approve", "BT-3: balance grows", "gray")]
        el = {"screenTime.backend": {"kind": "container", "metadata": {"path": "src/backend"}},
              "screenTime.reports": {"kind": "container", "metadata": {"path": "src/reports"}}}
        r = run_check(export(steps, elements=el), GOOD_FILES, s.DRAFT)
        self.assertEqual(r.errors, [])
        self.assertTrue(any("new endpoint planned" in i for i in r.info))
        self.assertTrue(any("new rule planned" in i and "BT-3" in i for i in r.info))
        self.assertTrue(any("src/reports" in w for w in r.warnings))


def git_repo():
    tmp = tempfile.TemporaryDirectory()
    root = pathlib.Path(tmp.name)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "spec" / "c4").mkdir(parents=True)
    (root / "src").mkdir()
    return tmp, root


def event(root, path, tool="Edit"):
    return json.dumps({"cwd": str(root), "tool_name": tool, "tool_input": {"file_path": str(path)}})


class TestFreeze(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root = git_repo()

    def tearDown(self):
        self.tmp.cleanup()

    def freeze(self):
        self.assertEqual(s.main(["freeze", "M3", "--guard", "spec/c4", "--root", str(self.root)]), 0)

    def test_not_frozen_allows_everything(self):
        self.assertIsNone(s.hook(event(self.root, self.root / "spec/c4/system.c4")))

    def test_frozen_denies_a_guarded_path(self):
        self.freeze()
        out = json.loads(s.hook(event(self.root, self.root / "spec/c4/bonus.c4")))
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("M3", out["hookSpecificOutput"]["permissionDecisionReason"])

    def test_frozen_denies_a_relative_path(self):
        self.freeze()
        self.assertIsNotNone(s.hook(event(self.root, "spec/c4/bonus.c4")))

    def test_frozen_allows_code_and_lookalike_paths(self):
        self.freeze()
        self.assertIsNone(s.hook(event(self.root, self.root / "src/app.ts")))
        self.assertIsNone(s.hook(event(self.root, self.root / "spec/c4-notes.md")))

    def test_thaw_lifts_it(self):
        self.freeze()
        self.assertEqual(s.main(["thaw", "--root", str(self.root)]), 0)
        self.assertIsNone(s.hook(event(self.root, self.root / "spec/c4/bonus.c4")))

    def test_freeze_file_is_not_in_the_working_tree(self):
        self.freeze()
        status = subprocess.run(["git", "-C", str(self.root), "status", "--porcelain"],
                                capture_output=True, text=True).stdout
        self.assertEqual(status.strip(), "")

    def test_malformed_event_fails_open(self):
        self.freeze()
        self.assertIsNone(s.hook("not json"))
        self.assertIsNone(s.hook(json.dumps({"cwd": "/definitely/not/here", "tool_input": {"file_path": "x"}})))


if __name__ == "__main__":
    unittest.main()
