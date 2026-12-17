#!/usr/bin/env python3
"""Self-test: kiem-tra-tc.py accepts a requirement code that waits for the BA (Sunny 2026-12-17) only when the
"Chưa đưa vào" section lists that code together with the BA question it waits for ("Chờ câu A1"); without a question
reference the code still counts as missing.

Throw-away files in a temp folder. Run: python -X utf8 scripts/selftest/test_tc_waiting_ba.py → RESULT: ALL OK.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
SRS = "# SRS\n| DEMO-S01-AC01 | Đăng nhập đúng thì vào cửa hàng |\n| DEMO-S01-AC02 | Sai mấy lần thì khóa: chưa rõ |\n"
ROW = ("| <a id=\"tc-001\"></a>TC-001 | Vào cửa hàng khi nhập đúng email và mật khẩu | Cao | Use case | - Chưa đăng nhập | "
       "1. Mở https://demo.example.test/.<br>2. Bấm `Sign in`. | Tài khoản `KH01` | Bước 2: vào cửa hàng. | "
       "Có trong tài liệu: đăng nhập đúng ([SRS, S01-AC01](../srs.md#demo-s01-ac01)). |  | Chưa chạy | Khách Thử | Chưa có |")
HEAD = ("| Mã | Tình huống | Ưu tiên | Kỹ thuật | Điều kiện trước | Các bước | Dữ liệu test | Kết quả mong đợi | Nguồn | "
        "Kết quả thực tế | Trạng thái | Người viết | Tự động hóa |\n|" + "---|" * 13)


def make_test_case(waiting_line):
    return (f"# Test case — Demo\n\n{HEAD}\n{ROW}\n\n## Câu hỏi cho BA\nKhông có.\n\n## Chưa đưa vào (chờ BA)\n{waiting_line}\n\n"
            "## Ghi nhận riêng\nKhông có.\n\n## Tự kiểm\n- 1 test case.\n\n## Lịch sử thay đổi\n| Ngày | Thay đổi |\n|---|---|\n| 2026-12-17 | Tạo mới |\n")


def missing_ac02(tmp, waiting_line):
    tc = tmp / "test-case.md"
    tc.write_text(make_test_case(waiting_line), encoding="utf-8")
    checker = next(ROOT.glob(".*/skills/tao-checklist-test-case/scripts/kiem-tra-tc.py"))
    r = subprocess.run([sys.executable, "-X", "utf8", str(checker), "--test-case", str(tc), "--nguon", str(tmp / "srs.md"),
                        "--ma", r"DEMO-(S\d{2}-AC\d{2})", "--tien-to", "DEMO"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    return any("chưa có dòng nào" in l and "AC02" in l for l in out.splitlines()), out


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "srs.md").write_text(SRS, encoding="utf-8")
        miss, out = missing_ac02(tmp, "- Khóa tài khoản sau nhiều lần sai ([SRS, S01-AC02](../srs/demo.md#demo-s01-ac02)): chưa biết ngưỡng. Chờ [câu A1](cau-hoi-cho-ba.md#a1).")
        check("mã chờ BA có link SRS và link câu hỏi BA: không báo thiếu", not miss, out[-400:])
        miss, out = missing_ac02(tmp, "- Khóa tài khoản sau nhiều lần sai ([SRS, S01-AC02](../srs/demo.md#demo-s01-ac02)): chưa biết ngưỡng. Chờ câu A1.")
        check("ghi 'Chờ câu A1' mà không có link tới câu hỏi BA: vẫn báo thiếu", miss, out[-400:])
        miss, out = missing_ac02(tmp, "- Khóa tài khoản sau nhiều lần sai ([SRS, S01-AC02](../srs.md#demo-s01-ac02)): để sau.")
        check("mã ở mục Chưa đưa vào mà không có câu hỏi BA: vẫn báo thiếu", miss, out[-400:])
        miss, out = missing_ac02(tmp, "- Không có.")
        check("mã không có ở đâu: báo thiếu", miss, out[-400:])
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
