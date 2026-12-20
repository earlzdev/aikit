"""Opt-in live classifier smoke test. Uses the signed-in Codex CLI in a disposable project."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"


def run(root, *args):
    return subprocess.check_output(args, cwd=root, text=True, timeout=180).strip()


def fixture(root):
    run(root, "git", "init", "-q")
    (root / ".acceptance").mkdir()
    (root / ".gitignore").write_text(".acceptance/\n")
    (root / "help.md").write_text("Save your fole.\n")
    (root / "access.py").write_text("def can_edit(owner, admin): return owner\n")
    (root / "verify.py").write_text(
        "from access import can_edit\nassert can_edit(False, True) and not can_edit(False, False)\n")
    cfg = {"adaptive": {"enabled": True},
           "checks": {"docs": {"command": "grep -q file help.md", "paths": ["help.md"], "cache": True},
                      "access": {"command": "python3 -B -c 'import access'", "paths": ["access.py"]},
                      "full": {"command": "python3 -B verify.py"}}}
    (root / "aikit.yml").write_text(json.dumps(cfg))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        fixture(root)
        registry = run(root, BIN/"adaptive", "map")
        for step, task, path, text, profile in [
            ("M1.1", "Correct spelling fole to file in help.md.", "help.md", "Save your file.", "light"),
            ("M1.2", "Allow admins as well as owners to edit in access.py.", "access.py",
             "def can_edit(owner, admin): return owner or admin", "strict")]:
            folder = root / ".acceptance" / step
            folder.mkdir()
            flags = ["--run", folder/"step"]
            for phase in ["before", "after"]:
                output = folder / phase
                brief = folder / (phase + ".txt")
                scope = "" if phase == "before" else run(root, BIN/"adaptive", "scope", *flags)
                if scope and json.loads(scope)["reuse_forecast"]:
                    selection = ["--reuse-forecast"]
                    print(step, phase, "reusing forecast", flush=True)
                else:
                    brief.write_text(f"{phase} change. Task: {task}\nRegistry: {registry}\nScope: {scope}")
                    run(root, BIN/"codex-kit", "run", "--role", "classifier", "--effort", "low",
                        "--step", step, "--brief", brief, "--output", output, "--timeout", "120")
                    advice = output/"report.txt"
                    print(step, phase, advice.read_text(), flush=True)
                    selection = ["--advice", advice]
                if phase == "before":
                    run(root, BIN/"adaptive", "plan", *flags, "--steps", step, "--advice", advice)
                    (root/path).write_text(text + "\n")
                else:
                    check = [BIN/"adaptive", "verify", *flags, *selection, "--environment", "local"]
                    result = json.loads(run(root, *check))
                    print(result["plan"]["profile"], result["plan"]["checks"], flush=True)
                    assert result["plan"]["profile"] == profile
                    assert ("full" in result["plan"]["checks"]) == (profile == "strict")
                    if profile == "light":
                        assert json.loads(run(root, *check))["results"][0]["cached"]
                    run(root, BIN/"adaptive", "gate", *flags, "--environment", "local")
        print(run(root, BIN/"stats"))


if __name__ == "__main__":
    main()
