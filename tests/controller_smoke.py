"""Opt-in real Codex step with an isolated clone of the plugin and a disposable project."""
import json
import subprocess
import tempfile
from pathlib import Path

BIN = Path(__file__).resolve().parents[1]/"bin"


def project(root):
    def git(*args):
        subprocess.run(["git", *args], cwd=root, check=True)
    git("init", "-q")
    (root/".gitignore").write_text(".acceptance/\n")
    (root/"guide.md").write_text("Save your fole.\n")
    (root/"PLAN.md").write_text("## → M1 — Guide · approved 2026-12-22\n### M1.1 — Fix the spelling typo fole to file in guide.md only.\n")
    policy = dict(adaptive=dict(enabled=True, controller=dict(max_calls=5,seconds=300)),
                  checks=dict(docs=dict(paths=["guide.md"], command="git diff --quiet HEAD -- guide.md || grep -Fxq 'Save your file.' guide.md", cache=True),
                              full=dict(command="test -s guide.md")))
    (root/"aikit.yml").write_text(json.dumps(policy))
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "base")
    return policy


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base/"sample"
        root.mkdir()
        project(root)
        subprocess.run([BIN/"codex-kit", "build", "--output", base/"package"], check=True)
        tools = base/"package/aikit/bin"
        cmd = [tools/"autopilot","run","M1","--runtime","codex","--environment","smoke"]
        try:
            result = json.loads(subprocess.check_output(cmd, cwd=root, timeout=360))
            assert result["status"] == "reviewed" and result["profile"] == "light"
            assert result["checks"] == ["docs"] and (root/"guide.md").read_text() == "Save your file.\n"
            assert json.loads(subprocess.check_output(cmd, cwd=root)) == result
        except Exception:
            for file in (root/".acceptance").rglob("*"):
                if file.name in {"progress.json", "report.txt", "stderr.txt"}:
                    print(file.name, file.read_text()[-900:])
            raise
        subprocess.run([tools/"stats", "M1"], cwd=root, check=True)
