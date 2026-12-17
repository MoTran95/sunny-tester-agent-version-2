#!/usr/bin/env python3
"""Self-test: the pre-push check accepts a failed smoke case only when an OPEN bug names that test case (Sunny 2026-12-17).

A failed case with an open bug ("Mở", "Chờ re-test", "Mở lại", or no status yet) → the bug id; closed bug ("Đóng"), a bug
about another case, or no bug → None (the gate still fails). "Không kết luận" is never accepted (handled by the caller).
Throw-away folders, no browser. Run: python -X utf8 scripts/selftest/test_push_gate_bug.py → RESULT: ALL OK.
"""
import importlib.util
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
BUG = "# [Đăng nhập] Form hiện ra khi tải lại\n\n## Test case liên quan\n{tc} (tải lại trang khi đã đăng nhập), tính năng Đăng nhập.\n\n{status}## Môi trường\n- staging\n"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("push_check", ROOT / "scripts" / "kiem-truoc-khi-push.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    open_bug = getattr(mod, "open_bug", None)
    check("lệnh kiểm có hàm tìm bug đang mở của ca smoke", open_bug is not None, "chưa có open_bug: ca Không đạt có bug vẫn chặn push mãi")
    if open_bug:
        with tempfile.TemporaryDirectory() as d:
            pdir = Path(d)
            bug_dir = pdir / "dang-nhap" / "bug"
            bug_dir.mkdir(parents=True)
            f = bug_dir / "BUG-001.md"
            f.write_text(BUG.format(tc="TC-007", status=""), encoding="utf-8")
            check("bug chưa ghi trạng thái (đang mở) ghi đúng TC-007: cho qua", open_bug(pdir, "dang-nhap/tc-007") == "BUG-001")
            f.write_text(BUG.format(tc="TC-007", status="## Trạng thái\n**Chờ re-test.** build 1.2\n\n"), encoding="utf-8")
            check("bug Chờ re-test: vẫn coi là đang mở", open_bug(pdir, "dang-nhap/tc-007") == "BUG-001")
            f.write_text(BUG.format(tc="TC-007", status="## Trạng thái\n**Đóng.** build 1.3\n\n"), encoding="utf-8")
            check("bug đã Đóng: không cho qua", open_bug(pdir, "dang-nhap/tc-007") is None)
            f.write_text(BUG.format(tc="TC-004", status=""), encoding="utf-8")
            check("bug ghi ca khác (TC-004): không cho qua TC-007", open_bug(pdir, "dang-nhap/tc-007") is None)
            f.unlink()
            check("không có bug: không cho qua", open_bug(pdir, "dang-nhap/tc-007") is None)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
