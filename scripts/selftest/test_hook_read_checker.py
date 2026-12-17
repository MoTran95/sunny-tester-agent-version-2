#!/usr/bin/env python3
"""Self-test: the hook lets the AI RUN or READ a checker, and still stops commands that WRITE to a checker.

Bug this guards (found 2026-12-17 in a customer-like run): `python -X utf8 scripts/su-that-srs.py --help 2>&1 | head -40`
was blocked as "may edit the checker", because the `>` inside `2>&1` counted as writing to a file. The AI had to drop the
command and guess. Redirects that only merge or discard output (2>&1, 2>/dev/null, 2>$null, >nul) are not writes.
Run: python -X utf8 scripts/selftest/test_hook_read_checker.py → RESULT: ALL OK.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("hook_check", ROOT / "scripts" / "hook-kiem.py")
    hk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hk)
    allowed = [
        "python -X utf8 scripts/su-that-srs.py --help 2>&1 | head -40",
        "python -X utf8 scripts/kiem-bang-chung-srs.py srs/a.md 2>/dev/null",
        "python -X utf8 scripts/su-that-srs.py xem a.jpg 2>$null",
        "grep -n chu_moi scripts/kiem-bang-chung-srs.py >nul",
    ]
    blocked = [
        "echo x > scripts/su-that-srs.py",
        "python -c \"open('scripts/kiem-bang-chung-srs.py','w').write('')\"",
        "sed -i 's/a/b/' scripts/kiem-bang-chung-srs.py",
        "cat a.py 2>&1 > scripts/su-that-srs.py",
    ]
    for cmd in allowed:
        r = hk.chan_sua("", cmd)
        check(f"chạy/đọc bộ kiểm được phép: {cmd}", not r, r)
    for cmd in blocked:
        r = hk.chan_sua("", cmd)
        check(f"ghi vào bộ kiểm vẫn bị chặn: {cmd}", bool(r), "không chặn")
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
