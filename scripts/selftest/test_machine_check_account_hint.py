#!/usr/bin/env python3
"""Self-test: the machine check offers the two ways to give a test account password, chat first, with no raw terminal command.

Sunny (2026-12-18): many customers (Antigravity) do not know how to open a terminal to type a hidden password; test accounts
need no hiding, so the AI offers both ways with pros and cons, typing in the chat being the easy one. `kiem-tra-may-moi.py` still printed
"mật khẩu gõ ẩn ở terminal" and `--go-mat-khau` commands. It also guessed the .env prefix from the project name only, so a
project with its own env_prefix looked like it had no account. Runs the real script in a throw-away folder (no .env of this repo).
Run: python -X utf8 scripts/selftest/test_machine_check_account_hint.py → RESULT: ALL OK.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def run(repo):
    r = subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "kiem-tra-may-moi.py")], cwd=repo,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return r.stdout + r.stderr


def account_lines(out):
    return [l for l in out.splitlines() if ".env" in l or "tài khoản" in l.lower()]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        shutil.copytree(ROOT / "scripts", repo / "scripts", ignore=shutil.ignore_patterns("__pycache__", "selftest"))
        (repo / ".du-an-hien-tai").write_text("demo", encoding="utf-8")
        (repo / "testing" / "demo").mkdir(parents=True)
        (repo / "testing" / "demo" / "auto-config.json").write_text(json.dumps({"env_prefix": "SHOP"}), encoding="utf-8")
        out = run(repo)
        lines = account_lines(out)
        text = "\n".join(lines)
        check("chưa có .env: có nhắc thêm tài khoản", bool(lines), out[-600:])
        check("chưa có .env: không đưa lệnh terminal thô (--go-mat-khau)", "--go-mat-khau" not in text, text)
        check("chưa có .env: nói hai cách, gõ trong chat là cách dễ nhất", "chat" in text and "dễ nhất" in text, text)
        (repo / ".env").write_text("SHOP_KH01_USER=a@example.test\nSHOP_KH01_PASSWORD=\n", encoding="utf-8")
        out = run(repo)
        text = "\n".join(account_lines(out))
        check("tiền tố env_prefix (SHOP): thấy tài khoản đã lưu, không báo 'chưa có khóa nào'", "chưa có khóa nào" not in text, text)
        check("mật khẩu còn trống: không đưa lệnh terminal thô (--go-mat-khau)", "--go-mat-khau" not in text, text)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
