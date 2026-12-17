#!/usr/bin/env python3
"""Self-test: the hook warning box on the overview page is fully English for projects written in English.

Bug this guards (found 2026-12-17 by the pre-push check): the box added to the overview when the hook does not run kept its
Vietnamese sentences on English pages, because khung_en.py had no English for them. The test asks the real
hook-kiem.trang_thai_hook() for every message (never ran / PostToolUse missing / Stop missing, for Claude Code and
Antigravity), wraps them like docs_pages does, translates with khung_en.english_text and requires no Vietnamese left.
Run: python -X utf8 scripts/selftest/test_khung_en_hook.py → prints RESULT: ALL OK when it passes.
"""
import html
import importlib.util
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from test_automation import khung_en  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def messages(hk, pm, stamps, changed):
    """Messages hook-kiem would show for this situation (its own functions, with the machine state replaced)."""
    f = Path(tempfile.mkdtemp()) / "hooks.json"
    f.write_text("{}", encoding="utf-8")
    hk.phan_mem_khai = lambda: (pm, f)
    hk.doc_dau = lambda: {pm: stamps} if stamps else {}
    hk.tep_lam_viec_da_doi = lambda since: changed
    return hk.trang_thai_hook()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("hook_kiem", ROOT / "scripts" / "hook-kiem.py")
    hk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hk)
    old = time.time() - 7200
    cases = {"hook chưa chạy lần nào": ({}, True),
             "PostToolUse không chạy": ({"lan_dau": old, "so_lan_sua": 2, "PreToolUse": old, "Stop": old}, False),
             "Stop không chạy": ({"lan_dau": old, "PreToolUse": old}, False)}
    for pm, app in (("cc", "Claude Code"), ("ag", "Antigravity")):
        for name, (stamps, changed) in cases.items():
            msgs = messages(hk, pm, stamps, changed)
            if not msgs:
                check(f"{app}, {name}: hook-kiem có câu cảnh báo", False, "không sinh câu nào: bài kiểm cần sửa theo hook-kiem.py")
                continue
            box = ("<b>Bộ kiểm tự động chưa chạy đủ trên máy này.</b><ul>"
                   + "".join(f"<li>{html.escape(x)}</li>" for x in msgs) + "</ul>")
            left = khung_en.leftover(khung_en.english_text(box))
            check(f"{app}, {name}: khung cảnh báo không còn chữ Việt", not left, str(left[:4]))
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
