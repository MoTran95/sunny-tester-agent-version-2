#!/usr/bin/env python3
"""Self-test: the smoke/regression flags "side effect" (PHU) and "deliberate wrong input N times" (SAI-N) are right.

Found 2026-12-18 in an AI trial of the smoke and regression skills on the sample project:
- the bare word "email" (the email field, "type the email") counted as a side effect, so every login case was flagged
  "có tác dụng phụ khó đảo ngược" and the AI had to tell the tester each time that the warning was wrong;
- "cố ý nhập sai đúng 3 lần" (one word between "sai" and the number) was not seen, so TC-015 got no SAI-3 flag and the
  regression skill did not mark it "run by hand".
Checks the real scripts on the sample project (read-only commands) and the shared patterns directly.
Run: python -X utf8 scripts/selftest/test_side_effect_lockout_flags.py → RESULT: ALL OK.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = "ecommerce-lite"
FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def run(*args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    return r.stdout + r.stderr


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def listed_flags():
    """{(feature, TC): flags} from liet-ke-tc.py."""
    out, feature, flags = run(".claude/skills/tao-smoke-test/scripts/liet-ke-tc.py", PROJECT), None, {}
    for line in out.splitlines():
        m = re.match(r"== (\S+) ", line)
        if m:
            feature = m.group(1)
            continue
        parts = [p.strip() for p in line.split("|")]
        if feature and len(parts) >= 3 and re.fullmatch(r"TC-\d+", parts[0]):
            flags[(feature, parts[0])] = parts[2].split()
    return flags


print("1. liet-ke-tc.py on the sample project")
flags = listed_flags()
check("lists the sample test cases", len(flags) >= 30, f"{len(flags)} rows")
for tc in ("TC-002", "TC-004", "TC-008", "TC-012"):
    check(f"login {tc} (only the email field) has no PHU", "PHU" not in flags.get(("dang-nhap", tc), ["?"]),
          str(flags.get(("dang-nhap", tc))))
check("login TC-015 ('cố ý nhập sai đúng 3 lần') has SAI-3", "SAI-3" in flags.get(("dang-nhap", "TC-015"), []),
      str(flags.get(("dang-nhap", "TC-015"))))
check("forgot-password TC-001 (email with OTP) keeps PHU", "PHU" in flags.get(("quen-mat-khau", "TC-001"), []),
      str(flags.get(("quen-mat-khau", "TC-001"))))

print("2. smoke and regression checks on the sample project (read-only)")
smoke_out = run("scripts/truy-vet-smoke.py", "kiem", PROJECT)
check("smoke kiem runs", "[kiem]" in smoke_out, smoke_out[-300:])
check("smoke kiem: no side-effect warning for login cases", "tác dụng phụ" not in smoke_out,
      "\n".join(l for l in smoke_out.splitlines() if "tác dụng phụ" in l))
reg_out = run("scripts/truy-vet-regression.py", "kiem", PROJECT)
check("regression kiem runs", "[kiem]" in reg_out, reg_out[-300:])
check("regression kiem: no side-effect warning for login cases", "tác dụng phụ" not in reg_out,
      "\n".join(l for l in reg_out.splitlines() if "tác dụng phụ" in l))

print("3. shared patterns")
sm = load("scripts/truy-vet-smoke.py", "truy_vet_smoke_selftest")
lockout = getattr(sm, "LOCKOUT", None)
check("truy-vet-smoke.py has one LOCKOUT pattern", lockout is not None)
if lockout is not None:
    for text, n in (("Ca này cố ý nhập sai 2 lần: chỉ chạy khi người dùng đồng ý", "2"),
                    ("Ca này cố ý nhập sai đúng 3 lần liên tiếp", "3"),
                    ("cố ý nhập sai tối đa 5 lần", "5")):
        m = lockout.search(text)
        check(f"LOCKOUT reads {n} in '{text[:40]}'", bool(m) and m.group(1) == n, str(m and m.group(0)))
    check("LOCKOUT ignores a case with no count", not lockout.search("Nhập sai mật khẩu một lần"))
    check("truy-vet-regression.py uses the same LOCKOUT",
          'LOCKOUT = sm.LOCKOUT' in (ROOT / "scripts/truy-vet-regression.py").read_text(encoding="utf-8"))
side = sm.SIDE_EFFECT
for text, want in (("2. Ở ô email nhập `abc`.", False),
                   ("Nhập đúng email và mật khẩu, nhấn Enter", False),
                   ("the `Email address` field still holds the email", False),
                   ("Nhận được email chứa OTP gồm 6 chữ số", True),
                   ("Mở hộp thư của email đã đăng ký", True),
                   ("Bấm `Gửi` để gửi yêu cầu duyệt", True),
                   ("Hệ thống gửi SMS tới số điện thoại", True),
                   ("The user receives an email with a reset link", True)):
    check(f"SIDE_EFFECT {'flags' if want else 'skips'} '{text[:40]}'", bool(side.search(text)) == want)

print("RESULT:", "ALL OK" if not FAILS else f"{len(FAILS)} FAIL: {FAILS}")
sys.exit(1 if FAILS else 0)
