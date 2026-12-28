#!/usr/bin/env python3
"""Self-test: a tester can repair a kit bug on their own machine, and only a proven, tester-approved repair is accepted.

Why (2026-12-23): the capture tool had a bug on Angular pages; the AI on the tester's machine found the cause but the kit only
allowed "report it to the kit maker", so the tester was stuck. scripts/repair-kit.py opens that door without letting the AI
loosen the checkers by itself. Uses a throw-away git repo with its own fake "GitHub"; no network, no browser.
Run: python -X utf8 scripts/selftest/test_repair_kit.py → RESULT: ALL OK.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
TOOL = "scripts/chup-thao-tac.py"
BUG, FIX = "def add(a, b):\n    return a - b\n", "def add(a, b):\n    return a + b\n"
PROOF = ("import importlib.util, os, sys\ns = importlib.util.spec_from_file_location('t', os.environ['KIT_DIR'] + '/scripts/chup-thao-tac.py')\n"
         "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\nsys.exit(0 if m.add(2, 3) == 5 else 1)\n")


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {str(detail)[-500:]}"))
    if not ok:
        FAILS.append(name)


def git(cwd, *a):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", "-c", "core.autocrlf=false", *a], cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r.stdout.strip()


def load(kit, name):
    spec = importlib.util.spec_from_file_location("m_" + name.replace("-", "_"), kit / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def rk(kit, *args):
    env = {k: v for k, v in os.environ.items() if k != "KIEM_BAN_SAO_HEAD"}
    r = subprocess.run([sys.executable, "-X", "utf8", str(kit / "scripts" / "repair-kit.py"), *args], cwd=kit, capture_output=True, text=True,
                       encoding="utf-8", stdin=subprocess.DEVNULL, env=env)
    return r.returncode, r.stdout + r.stderr


def apply_as_tester(kit, rid, answer="dong y"):
    """What happens when a person runs `apply` in a terminal and types the confirmation."""
    m, out = load(kit, "repair-kit"), io.StringIO()

    class Terminal(io.StringIO):
        def isatty(self):
            return True
    old, sys.stdin = sys.stdin, Terminal(answer + "\n")
    try:
        with contextlib.redirect_stdout(out):
            m.apply(rid)
    except SystemExit as e:
        out.write(str(e.code))
    finally:
        sys.stdin = old
    return out.getvalue()


def integrity(kit):
    return load(kit, "kiem-bang-chung-srs").kiem_toan_ven()


def text(p):
    return p.read_text(encoding="utf-8")


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    os.environ.pop("KIEM_BAN_SAO_HEAD", None)
    tmp = Path(tempfile.mkdtemp(prefix="test-repair-kit-"))
    try:
        maker, kit = tmp / "maker", tmp / "kit"
        for f in ("repair-kit.py", "kit_source.py", "kiem-bang-chung-srs.py", "hook-kiem.py", "_venv.py"):
            (maker / "scripts").mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / "scripts" / f, maker / "scripts" / f)
        write(maker / TOOL, BUG)
        write(maker / "scripts" / "selftest" / "test_keep.py",
              PROOF.replace("m.add(2, 3) == 5", "hasattr(m, 'add')"))
        write(maker / ".gitignore", ".kit-repair/\n.kit-repairs.json\n__pycache__/\n")
        git(maker, "init", "-q", "-b", "main"); git(maker, "add", "-A"); git(maker, "commit", "-qm", "kit")
        git(tmp, "clone", "-q", str(maker), "kit")
        git(kit, "config", "core.autocrlf", "false")

        print("1. AI không tự nới bộ kiểm được")
        hk = load(kit, "hook-kiem")
        r = hk.chan_sua(str(kit / TOOL), "")
        check("sửa thẳng bộ kiểm bị chặn, lời chặn chỉ đường tự sửa", "repair-kit.py" in r and "Không bảo người dùng gửi lỗi" in r, r)
        for c in ("python -X utf8 scripts/repair-kit.py apply r1", "echo dong y | python scripts/repair-kit.py apply r1",
                  "cmd /c .kit-repair\\r1\\approve-repair.bat", "echo {} > .kit-repairs.json", "cp a.json .kit-repair/r1/result.json"):
            check(f"AI bị chặn: {c}", bool(hk.chan_sua("", c)), "không chặn")
        check("AI bị chặn sửa sổ duyệt", bool(hk.chan_sua(str(kit / ".kit-repairs.json"), "")))
        for c in ('python -X utf8 scripts/repair-kit.py start scripts/chup-thao-tac.py --reason "Bo kit cong hai so ra sai"', "python -X utf8 scripts/repair-kit.py check r1"):
            check(f"AI được chạy: {c[:60]}", not hk.chan_sua("", c), hk.chan_sua("", c))
        check("AI được sửa bản chép", not hk.chan_sua(str(kit / ".kit-repair" / "r1" / "new" / TOOL), ""))
        write(kit / TOOL, FIX)
        check("sửa thẳng không qua duyệt vẫn là lỗi", bool(integrity(kit)[0]))
        git(kit, "checkout", "--", TOOL)

        print("2. Bản sửa phải được chứng minh")
        check("phần khóa không sửa được", rk(kit, "start", "scripts/hook-kiem.py", "--reason", "x")[0] != 0)
        for bad in ("Hàm add() trả về sai số", "Thẻ có overflow bị coi là ẩn", "sai"):
            check(f"lý do không phải lời thường thì từ chối: {bad}", rk(kit, "start", TOOL, "--reason", bad)[0] != 0)
        c, o = rk(kit, "start", TOOL, "--reason", "Bộ kit cộng hai số ra sai")
        check("tạo được bản nháp r1", c == 0 and (kit / ".kit-repair/r1/new" / TOOL).exists(), o)
        d = kit / ".kit-repair" / "r1"
        c, o = rk(kit, "check", "r1")
        check("chưa sửa gì: chưa đạt", c == 1, o)
        write(d / "new" / TOOL, FIX); write(d / "test.py", "import sys\nsys.exit(0)\n")
        c, o = rk(kit, "check", "r1")
        check("bài thử không trượt trên bản cũ: chưa đạt", c == 1 and "không trượt" in o, o)
        write(d / "test.py", PROOF); write(d / "new" / TOOL, FIX.replace("def add", "add = None\ndef plus") + "del add\n")
        check("bản sửa chưa hết lỗi: chưa đạt", rk(kit, "check", "r1")[0] == 1)
        write(d / "test.py", PROOF.replace("m.add(2, 3) == 5", "getattr(m, 'plus', lambda a, b: 0)(2, 3) == 5"))
        c, o = rk(kit, "check", "r1")
        check("bản sửa làm hỏng bài tự kiểm khác: chưa đạt", c == 1 and "test_keep.py hỏng" in o, o)
        write(d / "test.py", PROOF); write(d / "new" / TOOL, FIX)
        c, o = rk(kit, "check", "r1")
        check("bản sửa đúng: đạt", c == 0 and "ĐẠT" in o, o)
        check("có tệp bấm đúp để đồng ý", any((d / n).exists() for n in ("approve-repair.bat", "approve-repair.command")), o)

        print("3. Chỉ người dùng áp dụng được")
        c, o = rk(kit, "apply", "r1")
        check("không có terminal thì từ chối", c != 0 and text(kit / TOOL) == BUG, o)
        o = apply_as_tester(kit, "r1", "")
        check("Enter trống là hủy", "Đã hủy" in o and text(kit / TOOL) == BUG, o)
        write(d / "new" / TOOL, FIX + "# thêm sau khi kiểm\n")
        check("sửa thêm sau khi kiểm thì không áp dụng", "DỪNG" in apply_as_tester(kit, "r1") and text(kit / TOOL) == BUG)
        write(d / "new" / TOOL, FIX)
        o = apply_as_tester(kit, "r1")
        check("gõ xác nhận thì áp dụng", text(kit / TOOL) == FIX, o)
        check("lời hiện cho người dùng không có tên tệp, lệnh", ".py" not in o and "sha" not in o and "Bộ kit cộng hai số ra sai" in o, o)
        err, note = integrity(kit)
        check("bộ kiểm nhận bản đã duyệt, chỉ nhắc", not err and any("đã duyệt" in x for x in note), (err, note))
        write(kit / TOOL, FIX + "# lén\n")
        check("sửa thêm sau khi duyệt lại là lỗi", bool(integrity(kit)[0]))
        write(kit / TOOL, FIX)
        git(kit, "commit", "-qam", "local")
        check("người dùng commit bản đã duyệt: không báo lỗi", not integrity(kit)[0], integrity(kit)[0])
        git(kit, "reset", "-q", "--soft", "HEAD~1"); git(kit, "reset", "-q")
        so = json.loads(text(kit / ".kit-repairs.json"))
        so["repairs"]["r9"] = {"files": {"scripts/repair-kit.py": load(kit, "repair-kit").sha(kit / "scripts/repair-kit.py")}}
        check("phần khóa không bao giờ được nhận là bản sửa riêng", "scripts/repair-kit.py" not in
              (write(kit / ".kit-repairs.json", json.dumps(so)) or load(kit, "kiem-bang-chung-srs").approved_repairs()))
        del so["repairs"]["r9"]; write(kit / ".kit-repairs.json", json.dumps(so))

        print("4. Cập nhật bộ kit không làm mất bản sửa còn cần")
        write(maker / "README.md", "moi\n"); git(maker, "add", "-A"); git(maker, "commit", "-qm", "docs")
        c, o = rk(kit, "update")
        check("bản mới chưa sửa lỗi: giữ bản sửa", c == 0 and (kit / "README.md").exists() and text(kit / TOOL) == FIX and not integrity(kit)[0], o)
        write(maker / TOOL, FIX + "# ban chinh thuc\n"); git(maker, "commit", "-qam", "fix")
        c, o = rk(kit, "update")
        check("bản mới đã sửa lỗi: bỏ bản sửa riêng", c == 0 and "ban chinh thuc" in text(kit / TOOL) and "bỏ bản sửa riêng" in o, o)
        check("không còn bản sửa nào", "bản gốc" in rk(kit, "status")[1])

        print("5. Bỏ bản sửa, trả lại bản gốc")
        rk(kit, "start", TOOL, "--reason", "Bộ kit cộng hai số ngược thứ tự")
        new = next((kit / ".kit-repair").glob("r*/new"))
        rid = new.parent.name
        write(new / TOOL, text(kit / TOOL).replace("return a + b", "return b + a  # ok"))
        write(new.parent / "test.py", "import os, sys\nsys.exit(0 if '# ok' in open(os.environ['KIT_DIR'] + '/scripts/chup-thao-tac.py').read() else 1)\n")
        c, o = rk(kit, "check", rid)
        apply_as_tester(kit, rid)
        used = "# ok" in text(kit / TOOL)
        c, o = rk(kit, "undo", rid)
        check("undo trả lại đúng bản gốc", used and c == 0 and not git(kit, "status", "--porcelain"), o)
    finally:
        def unlock(fn, path, _):
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        shutil.rmtree(tmp, onerror=unlock)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
