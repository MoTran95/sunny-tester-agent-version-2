#!/usr/bin/env python3
"""Self-test: a checker that differs from GitHub shows the red box on this machine but never changes the committed page.

Why (2026-12-27): the box used to be written into testing/<project>/index.html. Every checker fix then made the page stale, the
push gate said no, and a second commit was needed after the push just to remove the box.
Run: python -X utf8 scripts/selftest/test_kit_status_box.py → RESULT: ALL OK.
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from test_automation import config, docs_pages  # noqa: E402

FAILS = []
CHECKER = "def kiem(srs):\n    return {'loi': %r}\n"
DIFFERS = "bằng chứng: BỘ KIỂM ĐÃ BỊ SỬA so với bản đã tải (x)"
CONTENT = "bằng chứng: dòng 9: chữ không có trên màn hình"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {str(detail)[:400]}"))
    if not ok:
        FAILS.append(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    real = config.ROOT
    with tempfile.TemporaryDirectory(prefix="test-kit-status-") as t:
        root = Path(t)
        (root / "scripts").mkdir()
        srs = root / "login.md"
        srs.write_text("# SRS\n", encoding="utf-8")
        box = root / docs_pages.KIT_STATUS_FILE

        def card(*errors):
            (root / "scripts" / "kiem-bang-chung-srs.py").write_text(CHECKER % (list(errors),), encoding="utf-8")
            sys.dont_write_bytecode = True
            return docs_pages._canh_bao_bang_chung(srs, "Login")
        config.ROOT = root
        try:
            clean = card()
            check("khớp GitHub: không có khung", not box.exists())
            differs = card(DIFFERS)
            check("bộ kiểm khác GitHub: trang không đổi một chữ", differs == clean, differs)
            check("khung đỏ vẫn hiện trên máy này", box.exists() and "khác bản trên GitHub" in box.read_text(encoding="utf-8"))
            check("lời trong khung không bảo git pull", "git pull" not in box.read_text(encoding="utf-8"))
            check("lỗi nội dung SRS vẫn nằm trong trang", "1 lỗi" in card(DIFFERS, CONTENT) and "1 lỗi" not in clean)
            card()
            check("khớp lại thì khung tự mất", not box.exists())
        finally:
            config.ROOT = real
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    check("tệp khung không lên GitHub", docs_pages.KIT_STATUS_FILE in ignored)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
