#!/usr/bin/env python3
"""Self-test: in regression-test.md, a Tầng 2 case that deliberately enters a wrong password 2+ times must be marked
"người dùng tự chạy tay", unless the project's auto-config.json says login.lockout = false (Sunny chose this on 2026-12-18).

    python -X utf8 scripts/selftest/test_regression_lockout_tier2.py
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
FAILED = []


def check(name, condition, detail=""):
    print(f"  [{'OK' if condition else 'FAIL'}] {name}" + (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILED.append(name)


TC = """# Test case — Đặt lịch

| Mã | Tình huống | Ưu tiên | Kỹ thuật | Điều kiện trước | Các bước | Dữ liệu test | Kết quả mong đợi | Nguồn | Kết quả thực tế | Trạng thái | Người viết | Tự động hóa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| <a id="tc-001"></a>TC-001 | Vào được màn hình | Cao | Luồng chính | - Đã đăng nhập | 1. Mở trang | | Hiện “Đặt lịch” | DL-S01-AC01 | | Chưa chạy | Lan | |
| <a id="tc-002"></a>TC-002 | Đăng nhập lại sau khi sai | Trung bình | Chuyển trạng thái | - Chưa đăng nhập<br>- Ca này cố ý nhập sai đúng 3 lần liên tiếp | 1. Nhập sai 3 lần<br>2. Nhập đúng | | Vào được | DL-S01-AC02 | | Chưa chạy | Lan | |
"""

REGRESSION = """# Bộ regression

| Tầng | Vùng | Mã case gốc | Lý do chọn |
|---|---|---|---|
| Tầng 1 | Luồng chính | [Đặt lịch · TC-001](dat-lich/test-case.md#tc-001) Vào được màn hình | Lõi |
| Tầng 2 | Đăng nhập lại | [Đặt lịch · TC-002](dat-lich/test-case.md#tc-002) Đăng nhập lại sau khi sai | Chọn khi đổi cách đếm lần sai.{note} |
| Tầng 3 | Toàn bộ | | Khi có lý do |
"""


def main():
    root = Path(tempfile.mkdtemp(prefix="selftest-rg-lockout-"))
    try:
        shutil.copytree(KIT / "scripts", root / "scripts", ignore=shutil.ignore_patterns("__pycache__", "selftest"))
        shutil.copytree(KIT / "memories" / "conventions", root / "memories" / "conventions")
        project = root / "testing" / "demo"
        feat = project / "dat-lich"
        feat.mkdir(parents=True)
        (root / "srs" / "demo").mkdir(parents=True)
        (root / "srs" / "demo" / "dat-lich.md").write_text("# SRS Đặt lịch\n", encoding="utf-8")
        (feat / "bang-soat-requirement.md").write_text("# Bảng phân tích\n", encoding="utf-8")
        (feat / "test-case.md").write_text(TC, encoding="utf-8")
        (feat / "truy-vet-cau-hinh.json").write_text(json.dumps({"ten_tinh_nang": "Đặt lịch", "tien_to": "DL", "srs": "srs/demo/dat-lich.md",
                                                                 "bang_soat": "testing/demo/dat-lich/bang-soat-requirement.md",
                                                                 "test_case": "testing/demo/dat-lich/test-case.md", "ten_ngan": {}}, ensure_ascii=False),
                                                     encoding="utf-8")

        def kiem(note, lockout):
            (project / "regression-test.md").write_text(REGRESSION.format(note=note), encoding="utf-8")
            config = {"login": {"lockout": lockout}} if lockout is not None else {"login": {}}
            (project / "auto-config.json").write_text(json.dumps(config), encoding="utf-8")
            r = subprocess.run([sys.executable, "-X", "utf8", str(root / "scripts" / "truy-vet-regression.py"), "kiem", "demo"], cwd=root,
                               capture_output=True, text=True, encoding="utf-8")
            return r.stdout + r.stderr

        out = kiem("", None)
        check("Tầng 2 case with 3 deliberate wrong inputs, no 'tự chạy tay', lockout unknown: reported", "dat-lich/TC-002 (Tầng 2" in out
              and "tự chạy tay" in out, out[-800:])
        out = kiem(" Người dùng tự chạy tay (cố ý nhập sai 3 lần).", None)
        check("same row marked 'người dùng tự chạy tay': not reported", "dat-lich/TC-002 (Tầng 2" not in out, out[-800:])
        out = kiem("", True)
        check("project says the system locks accounts: still reported", "dat-lich/TC-002 (Tầng 2" in out, out[-800:])
        out = kiem(" Chạy tự động được (dự án ghi không khóa).", False)
        check("project auto-config says lockout = false: may run automatically, not reported", "dat-lich/TC-002 (Tầng 2" not in out, out[-800:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAIL: " + "; ".join(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
