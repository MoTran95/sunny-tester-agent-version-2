#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiểm nhanh scripts/group_failures.py bằng DỮ LIỆU THỬ du-lieu-thu-gom-loi.json (không phải lượt chạy thật,
không nằm trong testing/*/run-results, không cần trình duyệt).

    python -X utf8 scripts/selftest/test_group_failures.py     # mong đợi: RESULT: ALL OK
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "group_failures.py"
DATA = HERE / "du-lieu-thu-gom-loi.json"
FAILED = []


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout


def check(name, cond):
    print(f"  [{'OK' if cond else 'FAIL'}] {name}")
    if not cond:
        FAILED.append(name)


code, out = run("--file", str(DATA), "--reps", "2")
rows = [l for l in out.splitlines() if l.startswith("| ") and not l.startswith("| #")]
check("thoát mã 0 và có đối chiếu khớp", code == 0 and "khớp, không ca nào bị bỏ sót" in out)
check("19 ca: 17 ca không Đạt nằm trong 10 nhóm", len(rows) == 10 and "17 ca nằm trong 10 nhóm / 17 ca" in out)
check("cùng thông báo khác số/email/ID thì gom (TC-002, 003, 004)", any("TC-002, TC-003, TC-004" in r and "| 3 |" in r for r in rows))
check("khác mã HTTP (404) thì tách nhóm riêng", any("HTTP 404" in r and "TC-005" in r for r in rows))
check("đường dẫn Windows và Unix gom chung (TC-008, TC-009)", any("TC-008, TC-009" in r for r in rows))
check("Không kết luận cùng lý do chỉ khác số giây gom chung", any("Không kết luận" in r and "TC-011, TC-012" in r for r in rows))
check("Bị chặn tách theo bug gây chặn", any("BUG-001" in r and "TC-014, TC-019" in r for r in rows) and any("BUG-002" in r and "TC-015" in r for r in rows))
check("ý phụ sai được gom riêng", any("Đạt kèm ý phụ sai" in r and "TC-016, TC-017" in r for r in rows))
check("bug đã gắn hiện ở nhóm", any("BUG-001 |" in r and "TC-002" in r for r in rows))
check("không in mật khẩu, token, email đầy đủ", "Abc12345xyz" not in out and "Zzz99999qqq" not in out and "SflKxwRJSM" not in out and "khach1@" not in out and "nguyen.van@" not in out)
check("ca Đạt không nằm trong bảng", "TC-001," not in out and "TC-018" not in out)
code1, out1 = run("--file", str(DATA), "--run", "1")
check("lượt toàn Đạt: báo không có gì để gom", code1 == 0 and "không có gì để gom" in out1)
code2, _ = run("--file", str(DATA), "--run", "9")
check("lượt không tồn tại: thoát mã 2", code2 == 2)

print("RESULT: " + ("ALL OK" if not FAILED else f"{len(FAILED)} FAILED"))
sys.exit(1 if FAILED else 0)
