#!/usr/bin/env python3
"""Self-test: a screenshot taken right after opening a page must have ALL its visible text written in the SRS (or a reason given).

Bug this guards (found 2026-12-17): for the first screen after opening a page, the capture tool compares the page with itself,
so its "new text" list is empty and the SRS check asked for nothing. The AI picked 6 labels for the login screen row and silently
dropped the "Show" button that is on screen. Rule now: right after "mở <địa chỉ>", every visible line counts as new for the user.
Throw-away screenshot data, no browser. Run: python -X utf8 scripts/selftest/test_first_screen_text.py → RESULT: ALL OK.
"""
import hashlib
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
SCREEN = "Sign in to your workspace\nEmail address\nPassword\nShow\nRemember me on this device\nSign in"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def shot(folder, name, steps, chu_moi):
    img = folder / name
    img.write_bytes(b"\xff\xd8 fake jpg " + name.encode())
    data = {"cong_cu": "chup-thao-tac.py", "anh": name, "sha256_anh": hashlib.sha256(img.read_bytes()).hexdigest(),
            "dia_chi_trang": "https://example.test/", "cac_buoc_truoc_do": steps, "chu_moi": chu_moi, "chu_mat": [],
            "chu_hien": SCREEN, "chu_thoang_qua": [], "vi_tri": []}
    Path(str(img) + ".chup.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return img


def errors(kbc, img, item):
    """Lỗi bộ kiểm báo cho một mục su-that (hàm kiểm một AC theo ảnh)."""
    res = kbc.sinh_o(dict(item, anh=img.name), img.parent)
    return [e for e in res[-1] if "dòng chữ mới" in e]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
    kbc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kbc)
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        first = shot(folder, "01-mo-trang.jpg", ["mở https://example.test/"], [])
        six = {"hien": ["Sign in to your workspace", "Email address", "Password", "Remember me on this device", "Sign in"]}
        e = errors(kbc, first, six)
        check("màn hình vừa mở trang: thiếu \"Show\" thì báo lỗi", any('"Show"' in x for x in e), f"không báo: {e}")
        e = errors(kbc, first, dict(six, hien=six["hien"] + ["Show"]))
        check("màn hình vừa mở trang: ghi đủ thì không báo", not e, str(e))
        e = errors(kbc, first, dict(six, bo_qua={"Show": "nút hiện mật khẩu, ghi ở dòng khác của SRS"}))
        check("màn hình vừa mở trang: nêu lý do bỏ \"Show\" thì không báo", not e, str(e))
        after = shot(folder, "02-bam-show.jpg", ["mở https://example.test/", "điền 'Password': 'x'", "bấm 'Show'"], ["Hide"])
        e = errors(kbc, after, {"hien": ["Hide"]})
        check("sau thao tác: vẫn chỉ đòi chữ mới (không đòi cả trang)", not e, str(e))
        e = errors(kbc, after, {"hien": ["Password"]})
        check("sau thao tác: thiếu chữ mới \"Hide\" vẫn báo", any('"Hide"' in x for x in e), str(e))
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
