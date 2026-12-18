#!/usr/bin/env python3
"""Self-test: saving a test account refuses an ID that already belongs to ANOTHER account, and suggests a valid ID.

Bug this guards (found 2026-12-18): `nhap-tai-khoan.py --ma KH01 --user b@x` silently replaced the account already saved as
KH01 (a@x), so tests then ran with the wrong account and nobody was told. A badly formed ID (accents, dashes) was refused,
but without a ready-to-use ID. Now: same ID + other user → stop and say the ID belongs to another account (without printing its
user name), the next free ID, and how to replace on purpose (--thay); same ID + same user → update (e.g. new password); bad ID → suggest the cleaned ID.
Throw-away folder, no .env of this repo touched. Run: python -X utf8 scripts/selftest/test_save_account_id.py → RESULT: ALL OK.
"""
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


def run(repo, *args, stdin=None):
    r = subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "nhap-tai-khoan.py"), "--project", "demo", *args],
                       input=stdin, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def env(repo):
    p = repo / ".env"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        (repo / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "nhap-tai-khoan.py", repo / "scripts")
        code, out = run(repo, "--ma", "KH01", "--user", "a@example.test")
        check("lưu tài khoản đầu tiên KH01", code == 0 and "DEMO_KH01_USER=a@example.test" in env(repo), out)
        code, out = run(repo, "--ma", "KH01", "--user", "b@example.test")
        check("ID trùng với tài khoản khác: dừng lại, không ghi đè", code != 0 and "DEMO_KH01_USER=a@example.test" in env(repo),
              f"mã thoát {code}; .env: {env(repo)!r}")
        check("ID trùng: nói rõ ID đang là của tài khoản khác (không in tên đăng nhập) và gợi ý ID trống KH02",
              "tài khoản khác" in out and "KH02" in out and "a@example.test" not in out, out)
        check("ID trùng: nói cách thay có chủ ý (--thay)", "--thay" in out, out)
        code, out = run(repo, "--ma", "KH01", "--user", "b@example.test", "--thay")
        check("có --thay: thay tài khoản KH01", code == 0 and "DEMO_KH01_USER=b@example.test" in env(repo), out)
        code, out = run(repo, "--ma", "KH01", "--user", "b@example.test", "--mat-khau-tu-stdin", stdin="Thu-Moi-1\n")
        check("cùng ID, cùng tên đăng nhập: cập nhật được (ví dụ đổi mật khẩu)", code == 0, out)
        code, out = run(repo, "--user", "d@example.test")
        check("không đưa ID: tự đặt ID trống đầu tiên (KH02), không hỏi người dùng", code == 0 and "DEMO_KH02_USER=d@example.test" in env(repo), out)
        code, out = run(repo, "--user", "D@Example.test", "--mat-khau-tu-stdin", stdin="Thu-Moi-2\n")
        check("không đưa ID, tên đăng nhập đã lưu: dùng lại đúng ID cũ (KH02), không tạo ID mới", code == 0 and "KH03" not in env(repo), out)
        code, out = run(repo, "--ma", "khách-1", "--user", "c@example.test")
        check("ID sai dạng: từ chối và gợi ý ID đã sửa KHACH1", code != 0 and "KHACH1" in out, out)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
