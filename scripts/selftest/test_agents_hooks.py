#!/usr/bin/env python3
"""Self-test (Antigravity build only): every hook command in .agents/hooks.json really runs scripts/hook-kiem.py.

Bug this guards (found 2026-12-17 in the Antigravity CLI log): Antigravity runs workspace hooks with the working folder set
to `.agents/`, so `python -X utf8 scripts/hook-kiem.py` looked for `.agents/scripts/hook-kiem.py`, failed every time, and
Antigravity "logged and ignored" the failure (https://antigravity.google/docs/hooks/): the checkers never ran on testers'
machines. This test runs each command the way Antigravity does (cmd.exe on Windows, sh elsewhere), from `.agents/` and from
the repo root, with a harmless PreToolUse input, and requires exit 0 plus a fresh "hook ran" stamp.
Skips (ALL OK) in a build without .agents/hooks.json. Run:
    python -X utf8 scripts/selftest/test_agents_hooks.py   → prints RESULT: ALL OK when it passes.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".agents" / "hooks.json"
STAMP = ROOT / ".hook-da-chay.json"
FAILS = []
INPUT = {"hookEventName": "PreToolUse", "toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}}


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def commands(data):
    out = []

    def walk(x, event):
        if isinstance(x, dict):
            if x.get("type") == "command" and x.get("command"):
                out.append((event, x["command"]))
            for k, v in x.items():
                walk(v, k if k in ("PreToolUse", "PostToolUse", "Stop", "SessionStart", "PreInvocation", "PostInvocation") else event)
        elif isinstance(x, list):
            for v in x:
                walk(v, event)
    walk(data, "")
    return out


def run_like_antigravity(cmd, cwd):
    shell = ["cmd.exe", "/c", cmd] if os.name == "nt" else ["sh", "-c", cmd]
    return subprocess.run(shell, cwd=cwd, input=json.dumps(INPUT), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=180)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not HOOKS.exists():
        print("  (bỏ qua: bản này không có .agents/hooks.json, không phải bản Antigravity)\n\nRESULT: ALL OK")
        return 0
    saved = STAMP.read_bytes() if STAMP.exists() else None
    try:
        cmds = commands(json.loads(HOOKS.read_text(encoding="utf-8")))
        check("hooks.json có lệnh gọi hook-kiem.py", any("hook-kiem.py" in c for _, c in cmds), str(cmds))
        for event, cmd in cmds:
            for where in (ROOT / ".agents", ROOT):
                if STAMP.exists():
                    STAMP.unlink()
                t0 = time.time()
                r = run_like_antigravity(cmd, where)
                ran = STAMP.exists() and STAMP.stat().st_mtime >= t0 - 1
                out = r.stdout.strip()
                json_ok = not out or out.startswith("{")
                label = f"{event}, đứng ở {'.agents/' if where != ROOT else 'gốc repo'}"
                check(f"{label}: lệnh chạy được (mã 0) và hook ghi dấu đã chạy", r.returncode == 0 and ran,
                      f"mã {r.returncode}, dấu đã chạy: {ran}, lỗi: {r.stderr.strip()[-300:]}")
                check(f"{label}: đầu ra là JSON hoặc rỗng (Antigravity đọc JSON)", json_ok, out[:200])
    finally:
        if saved is not None:
            STAMP.write_bytes(saved)
        elif STAMP.exists():
            STAMP.unlink()
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
