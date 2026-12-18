#!/usr/bin/env python3
"""Self-test: the smoke/regression flags "side effect" (PHU) and "deliberate wrong input N times" (SAI-N) are right.

Found 2026-12-18 in an AI trial of the smoke and regression skills:
- the bare word "email" (the email field, "type the email") counted as a side effect, so every login case was flagged
  "có tác dụng phụ khó đảo ngược" and the AI had to tell the tester each time that the warning was wrong;
- "cố ý nhập sai đúng 3 lần" (one word between "sai" and the number) was not seen, so that case got no SAI-3 flag and the
  regression skill did not mark it "run by hand".
Runs the real listing script on a made-up project in a throw-away folder (no project of this repo is needed, so it also
runs in the customer copy), and checks the patterns shared by the smoke and regression checks.
Run: python -X utf8 scripts/selftest/test_side_effect_lockout_flags.py → RESULT: ALL OK.
"""
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# .claude/skills (Claude Code) or .agents/skills (Antigravity copy)
LISTER = next(ROOT.glob(".*/skills/tao-smoke-test/scripts/liet-ke-tc.py")).relative_to(ROOT).as_posix()
FAILS = []
HEADER = ("| Mã | Tình huống | Ưu tiên | Điều kiện trước | Các bước | Dữ liệu test | Kết quả mong đợi | Nguồn "
          "| Kết quả thực tế | Trạng thái | Người viết | Tự động hóa |")
# (code, precondition, steps, expected): made-up login / reset cases written the way the test case skill writes them
CASES = [
    ("TC-001", "Chưa đăng nhập", "1. Mở trang.<br>2. Nhập đúng email và mật khẩu, nhấn Enter.", "Vào trang chủ."),
    ("TC-002", "Chưa đăng nhập", "1. Mở trang.<br>2. Ở ô email nhập `abc`.", "Báo lỗi ở ô email."),
    ("TC-003", "- Chưa đăng nhập<br>- Ca này cố ý nhập sai đúng 3 lần liên tiếp: chỉ chạy khi người dùng đã đồng ý",
     "1. Nhập sai mật khẩu 3 lần.<br>2. Nhập đúng.", "Đăng nhập được."),
    ("TC-004", "Ca này cố ý nhập sai 2 lần: chỉ chạy khi người dùng đã đồng ý", "1. Nhập sai 2 lần.", "Báo sai."),
    ("TC-005", "Đọc được hộp thư của email đã đăng ký", "1. Nhập email đã đăng ký.<br>2. Mở email chứa OTP.",
     "Nhận được email chứa OTP 6 chữ số."),
]


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def listed_flags():
    """Copy the listing script and what it imports into a throw-away folder with one made-up project; {TC: flags}."""
    tmp = Path(tempfile.mkdtemp(prefix="selftest-flags-"))
    try:
        for rel in (LISTER, "scripts/test_automation/__init__.py", "scripts/test_automation/ngon_ngu.py",
                    "memories/conventions/xuat-ban-tieng-anh.md"):
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, tmp / rel)
        rows = [HEADER, "|" + "---|" * 12]
        rows += [f"| {c} | Tình huống {c} | Cao | {pre} | {steps} | - | {exp} | Suy luận | | Chưa chạy | Thử | Không |"
                 for c, pre, steps, exp in CASES]
        tc = tmp / "testing" / "du-an-thu" / "dang-nhap" / "test-case.md"
        tc.parent.mkdir(parents=True)
        tc.write_text("# Test case\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(tmp / LISTER), "du-an-thu"], cwd=tmp, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=120)
        flags = {}
        for line in r.stdout.splitlines():
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 3 and re.fullmatch(r"TC-\d+", parts[0]):
                flags[parts[0]] = parts[2].split()
        return flags, r.stdout + r.stderr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


print("1. liet-ke-tc.py on a made-up project")
flags, out = listed_flags()
check("lists the 5 made-up cases", len(flags) == 5, out[-400:])
for tc in ("TC-001", "TC-002"):
    check(f"{tc} (only the email field) has no PHU", "PHU" not in flags.get(tc, ["?"]), str(flags.get(tc)))
check("TC-003 ('cố ý nhập sai đúng 3 lần') has SAI-3", "SAI-3" in flags.get("TC-003", []), str(flags.get("TC-003")))
check("TC-004 ('cố ý nhập sai 2 lần') has SAI-2", "SAI-2" in flags.get("TC-004", []), str(flags.get("TC-004")))
check("TC-005 (email with OTP) has PHU", "PHU" in flags.get("TC-005", []), str(flags.get("TC-005")))

print("2. patterns shared by the smoke and regression checks")
spec = importlib.util.spec_from_file_location("truy_vet_smoke_selftest", ROOT / "scripts/truy-vet-smoke.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)
lockout = getattr(sm, "LOCKOUT", None)
check("truy-vet-smoke.py has one LOCKOUT pattern", lockout is not None)
smoke_src = (ROOT / "scripts/truy-vet-smoke.py").read_text(encoding="utf-8")
check("truy-vet-smoke.py uses LOCKOUT, no second copy of the pattern",
      "LOCKOUT.search(" in smoke_src and 'r"cố ý nhập sai (\\d+) lần"' not in smoke_src)
check("truy-vet-regression.py uses the same LOCKOUT",
      "LOCKOUT = sm.LOCKOUT" in (ROOT / "scripts/truy-vet-regression.py").read_text(encoding="utf-8"))
if lockout is not None:
    for text, n in (("Ca này cố ý nhập sai 2 lần: chỉ chạy khi người dùng đồng ý", "2"),
                    ("Ca này cố ý nhập sai đúng 3 lần liên tiếp", "3"),
                    ("cố ý nhập sai tối đa 5 lần", "5")):
        m = lockout.search(text)
        check(f"LOCKOUT reads {n} in '{text[:40]}'", bool(m) and m.group(1) == n, str(m and m.group(0)))
    check("LOCKOUT ignores a case with no count", not lockout.search("Nhập sai mật khẩu một lần"))
for text, want in (("2. Ở ô email nhập `abc`.", False),
                   ("Nhập đúng email và mật khẩu, nhấn Enter", False),
                   ("the `Email address` field still holds the email", False),
                   ("Nhận được email chứa OTP gồm 6 chữ số", True),
                   ("Mở hộp thư của email đã đăng ký", True),
                   ("Bấm `Gửi` để gửi yêu cầu duyệt", True),
                   ("Hệ thống gửi SMS tới số điện thoại", True),
                   ("The user receives an email with a reset link", True)):
    check(f"SIDE_EFFECT {'flags' if want else 'skips'} '{text[:40]}'", bool(sm.SIDE_EFFECT.search(text)) == want)

print("RESULT:", "ALL OK" if not FAILS else f"{len(FAILS)} FAIL: {FAILS}")
sys.exit(1 if FAILS else 0)
