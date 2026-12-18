#!/usr/bin/env python3
"""Self-test: scripts/kiem-tra-ro-mat-khau.py also finds tokens from .env (Jira, GitLab, Figma) in repo files, not only passwords.

    python -X utf8 scripts/selftest/test_token_leak_check.py
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER = HERE.parent / "kiem-tra-ro-mat-khau.py"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
FAILED = []


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


def run(root):
    r = subprocess.run([sys.executable, "-X", "utf8", str(root / "scripts" / "kiem-tra-ro-mat-khau.py")], cwd=root,
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def main():
    root = Path(tempfile.mkdtemp(prefix="selftest-token-leak-"))
    try:
        (root / "scripts").mkdir()
        shutil.copy2(CHECKER, root / "scripts" / "kiem-tra-ro-mat-khau.py")
        (root / ".env").write_text("DEMO_KH01_PASSWORD=Mat-khau-thu-1\nJIRA_EMAIL=tester@vi-du.test\nJIRA_API_TOKEN=jira-token-abc123\n"
                                   "JIRA_PAT=pat-xyz-98765\nGITLAB_TOKEN=glpat-qwerty-555\nFIGMA_TOKEN=figd_token_777\n"
                                   "FIGMA_API_URL=https://api.figma.com\nDEMO_URL=https://staging.vi-du.test\n", encoding="utf-8")
        notes = root / "evidence" / "demo" / "tai-lieu"
        notes.mkdir(parents=True)
        (notes / "clean.md").write_text("Không có gì nhạy cảm. https://api.figma.com https://staging.vi-du.test tester@vi-du.test\n", encoding="utf-8")
        code, out = run(root)
        check("clean repo: exit 0, URLs and email are not treated as secrets", code == 0 and "5 khóa" in out, out)
        for key, value in (("GITLAB_TOKEN", "glpat-qwerty-555"), ("FIGMA_TOKEN", "figd_token_777"), ("JIRA_API_TOKEN", "jira-token-abc123"),
                           ("JIRA_PAT", "pat-xyz-98765"), ("DEMO_KH01_PASSWORD", "Mat-khau-thu-1")):
            leak = notes / "leak.md"
            leak.write_text(f"ghi chú dán nhầm: {value}\n", encoding="utf-8")
            code, out = run(root)
            check(f"{key} pasted into a file is found (exit 1, key named, value never printed)",
                  code == 1 and key in out and value not in out, out)
            leak.unlink()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
