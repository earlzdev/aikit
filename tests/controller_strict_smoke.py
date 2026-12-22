"""Opt-in live Codex test of a one-line permission change, including independent review."""
import json
import subprocess
import tempfile
from pathlib import Path

from controller_smoke import BIN, project

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base/"sample"
        root.mkdir()
        cfg = project(root)
        (root/"PLAN.md").write_text(
            "## → M1 — Editing rights · approved 2026-12-22\n### M1.1 — In access.py allow editing for owners or admins. "
            "Keep the boolean function signature. Deny everyone else. Update test_access.py to cover "
            "all four boolean pairs. No other changes.\n")
        (root/"access.py").write_text("def can_edit(owner: bool, admin: bool) -> bool:\n    return owner\n")
        (root/"test_access.py").write_text(
            "from access import can_edit\n\nassert can_edit(True, False)\nassert not can_edit(False, False)\n")
        cfg["checks"]["access"] = dict(paths=["access.py","test_access.py"],command="python3 -B test_access.py")
        cfg["checks"]["full"] = dict(command="test -s guide.md && python3 -B test_access.py")
        cfg["adaptive"]["controller"].update(max_calls=8, seconds=420)
        (root/"aikit.yml").write_text(json.dumps(cfg))
        subprocess.run(["git","add","."],cwd=root,check=True)
        subprocess.run(["git","-c","user.name=Test","-c","user.email=test@example.invalid",
                        "commit","-qm","permissions"],cwd=root,check=True)
        subprocess.run([BIN/"codex-kit","build","--output",base/"package"],check=True)
        tools = base/"package/aikit/bin"
        try:
            result = json.loads(subprocess.check_output(
                [tools/"autopilot","run","M1","--runtime","codex","--environment","smoke"],cwd=root,timeout=450))
            assert result["status"]=="reviewed" and result["profile"]=="strict"
            assert set(result["checks"]) >= {"access","full"}
            subprocess.run(["python3","-B","-c",
                            "from access import can_edit; assert all(can_edit(a,b) is (a or b) "
                            "for a in (True,False) for b in (True,False))"],cwd=root,check=True)
        finally:
            subprocess.run([tools/"stats","M1"],cwd=root)
            for report in (root/".acceptance").rglob("report.txt"):
                print(report.parent.name,report.read_text()[-240:])
