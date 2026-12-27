#!/usr/bin/env python3
"""Kiểm trước khi push: chạy mọi lệnh kiểm và một vòng smoke thật (bản tiếng Việt và tiếng Anh) trên đúng bản sẽ push.

Cách dùng (từ gốc repo):
    python -X utf8 scripts/kiem-truoc-khi-push.py                  # kiểm đủ, mất vài phút
    python -X utf8 scripts/kiem-truoc-khi-push.py --khong-chay-that  # bỏ phần chạy smoke trên trang thật (không mạng, không .env)
    python -X utf8 scripts/kiem-truoc-khi-push.py --giu            # giữ bản sao tạm để mở trang kết quả xem tận mắt

Kiểm bản đã commit (HEAD), không kiểm thay đổi chưa commit: lệnh chép HEAD ra một thư mục tạm bằng `git archive`
rồi làm mọi việc trong đó, nên dữ liệu dự án thật và file đang sửa dở (kể cả của phiên khác) không bị đụng.

1. Lệnh kiểm tự động: tên cũ (tra-ten-cu --kiem), bộ nhớ và trang HTML (kiem-tra-bo-nho), lẫn dự án (kiem-tra-lan-du-an),
   selftest thư viện chạy test (run_selftest), quy tắc trên mọi tệp (hook-kiem --kiem-toan-bo: script test, SRS, sơ đồ,
   bằng chứng), mọi scripts/selftest/test_*.py đã commit. GitHub chạy đúng lệnh này mỗi lần push (.github/workflows/kiem-tra.yml).
   Kèm một máy học viên giả: đang ở bản đã đưa lên GitHub, có một dự án và tên người test, rồi cập nhật lên bản sắp đưa lên.
   Không cập nhật được, mất dữ liệu hoặc cập nhật xong bộ kiểm báo lỗi thì không đạt.
2. Smoke thật trên địa chỉ trong auto-config.json của dự án (mặc định đọc .du-an-hien-tai):
   - bản tiếng Việt: dự án như đang commit; đăng nhập các tài khoản smoke cần, chạy --smoke, ghi lượt, sinh trang;
   - bản tiếng Anh: thay thư mục dự án bằng bộ mẫu `evidence/<dự-án>/_src/kiem-truoc-khi-push/en/` (nếu có), chạy như trên,
     rồi kiểm mọi trang HTML của dự án không còn chữ tiếng Việt (khung_en.leftover).
   Cần .env có tài khoản (chép vào bản sao tạm, xóa cùng thư mục tạm). Ca smoke không Đạt thì lệnh báo không đạt.

Thoát mã 0 = đạt hết, nên push; mã 1 = có mục không đạt (in phần cuối đầu ra của mục đó).
"""
import argparse
import ast
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def venv_python():
    """Python có Playwright, cùng thứ tự với scripts/_venv.py (.venv của repo, rồi ~/.venvs/playwright); không có thì Python đang chạy."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import _venv  # noqa: E402
    found = _venv.venv_pythons()
    return str(found[0]) if found else sys.executable


PY = venv_python()
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
ENV["KIEM_BAN_SAO_HEAD"] = "1"   # bản sao HEAD (git archive, không phải bản git): bộ kiểm bỏ phần so với GitHub
RESULTS = []  # (tên mục, đạt?, ghi chú, giây)


def run(cmd, cwd, timeout=900):
    """Chạy lệnh, trả (mã thoát, đầu ra gộp)."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"quá {timeout} giây, đã dừng"


def record(name, ok, note="", started=None, output=""):
    secs = time.time() - started if started else 0
    RESULTS.append((name, ok, note, secs))
    print(f"  [{'ĐẠT' if ok else 'KHÔNG ĐẠT'}] {name}" + (f" — {note}" if note else "") + f" ({secs:.0f} giây)", flush=True)
    if not ok and output:
        tail = "\n".join(output.strip().splitlines()[-15:])
        print("      " + tail.replace("\n", "\n      "))


def step(name, cmd, cwd, ok_test=None, note_from=None, timeout=900):
    started = time.time()
    code, out = run(cmd, cwd, timeout)
    ok = code == 0 if ok_test is None else ok_test(code, out)
    record(name, ok, note_from(out) if note_from else ("" if ok else f"mã thoát {code}"), started, out)
    return ok, out


def last_line(pattern):
    return lambda out: next((l.strip() for l in reversed(out.splitlines()) if re.search(pattern, l)), "")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.strip()


# ---------- 1. lệnh kiểm tự động ----------

def static_checks(copy):
    print("\n1. Lệnh kiểm tự động (trên bản sao của HEAD)")
    step("Không còn gọi tên hàm/hằng cũ", [PY, "-X", "utf8", "scripts/tra-ten-cu.py", "--kiem"], copy)
    step("Bộ nhớ, trang HTML khớp nguồn", [PY, "-X", "utf8", "scripts/kiem-tra-bo-nho.py"], copy,
         ok_test=lambda c, o: c == 0 and re.search(r"^0 lỗi\.", o, re.M) is not None, note_from=last_line(r"lỗi"))
    step("Không lẫn thông tin giữa các dự án", [PY, "-X", "utf8", "scripts/kiem-tra-lan-du-an.py"], copy, note_from=last_line(r"\S"))
    step("Selftest thư viện chạy test", [PY, "-X", "utf8", "scripts/selftest/run_selftest.py"], copy,
         ok_test=lambda c, o: c == 0 and "RESULT: ALL OK" in o, note_from=last_line(r"RESULT"))
    step("Quy tắc: script test, SRS, sơ đồ, bằng chứng (mọi tệp)", [PY, "-X", "utf8", "scripts/hook-kiem.py", "--kiem-toan-bo"], copy,
         note_from=last_line(r"Kết quả"))
    for t in sorted((copy / "scripts" / "selftest").glob("test_*.py")):
        step(f"Test {t.name}", [PY, "-X", "utf8", f"scripts/selftest/{t.name}"], copy, note_from=last_line(r"\S"))


def student_upgrade(base):
    """A machine on the released version, with a project of its own, must reach the version about to be pushed and lose nothing.
    Added 2026-12-27: nothing tested this path, so a release that blocked every machine with a project was found only by luck."""
    started, name = time.time(), "Máy học viên có dự án lên được bản này, không mất gì"

    def g(where, *args):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args], cwd=where, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout + r.stderr).strip()
    head, branch = git("rev-parse", "HEAD"), git("rev-parse", "--abbrev-ref", "HEAD")
    released = git("rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}")
    if not released or released == head:   # already pushed (GitHub runs this after the push), or no remote: the version before
        released = git("rev-parse", "-q", "--verify", "HEAD~1")
    if not released:
        return record(name, True, "chưa có bản trước để so, bỏ qua", started)
    hub, pc, env = base / "hub.git", base / "hoc-vien", {k: v for k, v in ENV.items() if k != "KIEM_BAN_SAO_HEAD"}
    old_env = dict(ENV)
    ENV.clear(), ENV.update(env)
    try:
        for args in (("clone", "-q", "--bare", str(ROOT), str(hub)), ("-C", str(hub), "update-ref", "refs/heads/release", released),
                     ("clone", "-q", "-b", "release", str(hub), str(pc))):
            code, out = g(base, *args)
            if code != 0:
                return record(name, False, "không dựng được máy giả", started, out)
        slug = "-".join(("du", "an", "thu", "cap", "nhat"))   # joined: the leak check must not find this project in the kit
        code, out = run([PY, "-X", "utf8", "scripts/tao-du-an.py", slug, " ".join(("Dự", "án", "thử", "cập", "nhật"))], pc)
        (pc / ".nguoi-test").write_text("Tester Thử\n", encoding="utf-8")
        (pc / ".env").write_text("KEEP_ME=1\n", encoding="utf-8")
        (pc / "testing" / slug / "ghi-chu.md").write_text("# Ghi chú\n\nCủa riêng máy này.\n", encoding="utf-8")
        own = {p: p.read_bytes() for d in ("memories/modules", "srs", "testing", "evidence") for p in (pc / d / slug).rglob("*")
               if p.is_file() and p.suffix != ".html"}
        own.update({pc / f: (pc / f).read_bytes() for f in (".nguoi-test", ".env", ".du-an-hien-tai")})
        shared = ("memories/MEMORY.md", "memories/project/overview.md")
        if code != 0 or not all(slug in (pc / f).read_text(encoding="utf-8") for f in shared):
            return record(name, False, "bản đã đưa lên không tạo được dự án", started, out)
        g(hub, "update-ref", "refs/heads/release", head)
        update, note = [PY, "-X", "utf8", "scripts/repair-kit.py", "update"], ""
        code, out = run(update, pc)
        if code != 0 and "--take-new" not in (pc / "scripts/repair-kit.py").read_text(encoding="utf-8"):
            # released before 2026-12-27: its update command cannot do this alone, testers paste the message with these steps
            blocked = [x.strip() for x in out.splitlines() if x.startswith("\t")]
            if blocked and g(pc, "stash", "push", "-q", "--", *blocked)[0] == 0:
                code, out = run(update, pc)
                code, out = (g(pc, "stash", "pop") if code == 0 else (code, out))
                note = "bản đang phát còn lệnh cập nhật cũ: PHẢI gửi học viên câu dán cập nhật"
        problems = [] if code == 0 and g(pc, "rev-parse", "HEAD")[1] == head else ["không lên được bản mới"]
        problems += [f"mất hoặc đổi {p.relative_to(pc).as_posix()}" for p, data in own.items() if not p.exists() or p.read_bytes() != data]
        problems += [f"mất dòng dự án trong {f}" for f in shared if slug not in (pc / f).read_text(encoding="utf-8")]
        if not problems:
            run([PY, "-X", "utf8", "scripts/build_docs.py", "--all"], pc)
            check_code, check_out = run([PY, "-X", "utf8", "scripts/kiem-tra-bo-nho.py"], pc)
            if check_code != 0:
                problems, out = ["cập nhật xong bộ kiểm báo lỗi"], check_out
        record(name, not problems, "; ".join(problems) or note or f"từ {released[:7]} lên {head[:7]}", started, out)
    finally:
        ENV.clear(), ENV.update(old_env)


# ---------- 2. smoke thật ----------

def smoke_accounts(project_dir):
    """Tài khoản cần đăng nhập sẵn cho các ca smoke (khóa `accounts` trong CASE_INFO của script)."""
    found = []
    text = (project_dir / "smoke-test.md").read_text(encoding="utf-8")
    for feature, tc in re.findall(r"\]\(([\w-]+)/test-case\.md#(tc-\d+)\)", text):
        script = project_dir / feature / "auto" / f"{tc}.py"
        if not script.exists():
            continue
        for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CASE_INFO" for t in node.targets):
                for acc in ast.literal_eval(node.value).get("accounts", []):
                    if acc not in found:
                        found.append(acc)
    return found


def conclusion_for(results, lang, today):
    """Kết luận viết từ kết quả thật của lượt kiểm (đủ khóa cho validate_conclusion)."""
    passed = [r for r in results if r["verdict"] == "Đạt"]
    others = [r for r in results if r["verdict"] != "Đạt"]
    n = len(results)
    if lang == "en":
        head = (f"Accept the build: all {n} smoke cases Passed in the pre-push check on {today}, run by script on a temporary copy."
                if not others else f"Cannot accept the build yet: {len(others)} of {n} smoke cases did not pass in the pre-push check on {today}.")
        return {"headline": head,
                "passed": [f"{r['code']} {r['title']}" for r in passed],
                "not_tested": [{"cases": r["code"], "status": r["verdict"], "reason": (r.get("reason") or "See the checks of this case in the run.")[:300]}
                               for r in others if r["verdict"] not in ("Không đạt", "Đạt kèm lỗi đã biết", "Đạt kèm ý phụ sai")],
                "risks": [{"title": "Smoke scope only", "detail": "This pre-push run covers the smoke cases only; a break in other journeys would not be caught here and is not checked."}],
                "suggestion": "Push only if every smoke case Passed; otherwise open the run page and fix the cause first."}
    head = (f"Nhận build: cả {n} case smoke Đạt trong lượt kiểm trước khi push ngày {today}, chạy bằng script trên bản sao tạm."
            if not others else f"Chưa thể nhận build: {len(others)} trong {n} case smoke không Đạt trong lượt kiểm trước khi push ngày {today}.")
    return {"headline": head,
            "passed": [f"{r['code']} {r['title']}" for r in passed],
            "not_tested": [{"cases": r["code"], "status": r["verdict"], "reason": (r.get("reason") or "Xem các ý kiểm của ca này trong lượt chạy.")[:300]}
                           for r in others if r["verdict"] not in ("Không đạt", "Đạt kèm lỗi đã biết", "Đạt kèm ý phụ sai")],
            "risks": [{"title": "Chỉ phủ smoke", "detail": "Lượt kiểm trước khi push chỉ chạy các ca smoke; hành trình khác hỏng thì lượt này không phát hiện, chưa kiểm."}],
            "suggestion": "Chỉ push khi mọi ca smoke Đạt; nếu không, mở trang kết quả của lượt và sửa nguyên nhân trước."}


def open_bug(pdir, case_id):
    """Bug đang mở (chưa "Đóng") ghi đúng test case này: 'dang-nhap/tc-007' → 'BUG-001', không có thì None.
    Sunny chốt 2026-12-17: ca smoke Không đạt vì lỗi thật của trang đã ghi bug thì cổng push cho qua (vẫn ghi rõ)."""
    feature, _, tc = (case_id or "").partition("/")
    code = tc.upper()
    bug_dir = pdir / feature / "bug"
    if not code or not bug_dir.exists():
        return None
    for md in sorted(bug_dir.glob("BUG-*.md")):
        text = md.read_text(encoding="utf-8")
        sec = re.search(r"^## (?:Test case liên quan|Related test case)[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        if not sec or not re.search(rf"\b{re.escape(code)}\b", sec.group(1)):
            continue
        status = re.search(r"^## (?:Trạng thái|Status)\s*\n+\s*\*\*([^*]+?)\.?\*\*", text, re.M)
        if status and status.group(1).strip() in ("Đóng", "Closed"):
            continue
        return md.stem
    return None


def smoke_run(copy, project, label, lang):
    pdir = copy / "testing" / project
    accounts = smoke_accounts(pdir)
    if accounts:
        ok, _ = step(f"[{label}] Đăng nhập {', '.join(accounts)}", [PY, "-X", "utf8", "scripts/auto_login.py", *accounts, "--headless"], copy, timeout=300)
        if not ok:
            return
    started = time.time()
    run_dir = copy / "evidence" / project / "chay-test"
    before = set(run_dir.glob("result-*.json"))  # repo có thể có sẵn file kết quả cũ (kể cả bản chạy tay): chỉ lấy file lượt này sinh ra
    code, out = run([PY, "-X", "utf8", "scripts/run_tests.py", "--project", project, "--smoke"], copy, timeout=1200)
    files = sorted(set(run_dir.glob("result-*.json")) - before, key=lambda f: f.stat().st_mtime)
    if not files:
        record(f"[{label}] Chạy smoke", False, "lượt chạy không sinh file kết quả", started, out)
        return
    data = json.loads(files[-1].read_text(encoding="utf-8"))
    results = data["results"]
    known = {r["code"]: open_bug(pdir, r.get("case_id")) for r in results if r["verdict"] == "Không đạt"}
    known = {k: v for k, v in known.items() if v}
    bad = [f"{r['code']} {r['verdict']}" for r in results if r["verdict"] != "Đạt" and r["code"] not in known]
    note = "; ".join(f"{k} Không đạt (đã có {v} đang mở)" for k, v in known.items())
    # chạy lỗi (code != 0) chỉ vì các ca Không đạt đã có bug thì không tính là lỗi
    ran_ok = code == 0 or (not bad and bool(known))
    record(f"[{label}] Chạy smoke", ran_ok and not bad and results != [],
           f"{len(results) - len(bad) - len(known)}/{len(results)} Đạt" + (f"; {note}" if note else "") + (f"; {', '.join(bad)}" if bad else ""),
           started, out if bad or not ran_ok else "")
    today = datetime.date.today().isoformat()
    cfile = pdir / f"ket-luan-kiem-truoc-push-{today}.json"
    cfile.write_text(json.dumps(conclusion_for(results, lang, today), ensure_ascii=False, indent=1), encoding="utf-8")
    step(f"[{label}] Ghi lượt và sinh trang kết quả",
         [PY, "-X", "utf8", "scripts/build_report.py", "add-run", "--project", project, "--build", "kiem-truoc-khi-push",
          "--results-files", str(files[-1].relative_to(copy)), "--conclusion-file", str(cfile.relative_to(copy)),
          "--note", "Pre-push check run (scripts/kiem-truoc-khi-push.py)" if lang == "en" else "Lượt kiểm trước khi push (scripts/kiem-truoc-khi-push.py)"],
         copy, timeout=300)
    step(f"[{label}] Sinh lại mọi trang", [PY, "-X", "utf8", "scripts/build_docs.py", "--all"], copy, timeout=600, note_from=last_line(r"trang"))


def english_copy(vi_copy, project, base):
    """Bản sao thứ hai: thư mục dự án thay bằng bộ mẫu tiếng Anh. Trả đường dẫn, hoặc None nếu dự án chưa có bộ mẫu."""
    fixture = vi_copy / "evidence" / project / "_src" / "kiem-truoc-khi-push" / "en"
    if not fixture.exists():
        return None
    en = base / "en"
    shutil.copytree(vi_copy, en, ignore=shutil.ignore_patterns("evidence", "__pycache__", ".phien-dang-nhap"))
    pdir = en / "testing" / project
    keep = {"auto-config.json", "auto-data.json"}
    for item in list(pdir.iterdir()):
        if item.name not in keep:
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    shutil.copytree(fixture, pdir, dirs_exist_ok=True, ignore=shutil.ignore_patterns("README.md", "__pycache__"))
    shutil.rmtree(en / "srs" / project, ignore_errors=True)
    (en / "evidence" / project).mkdir(parents=True, exist_ok=True)
    return en


def english_leftover(en, project):
    started = time.time()
    sys.path.insert(0, str(en / "scripts"))
    from test_automation import khung_en  # noqa: E402  (bản trong bản sao: đúng bản sắp push)
    left = {}
    for f in sorted((en / "testing" / project).rglob("*.html")):
        words = khung_en.leftover(f.read_text(encoding="utf-8"))
        if words:
            left[str(f.relative_to(en))] = words[:6]
    record("[Tiếng Anh] Trang HTML không còn chữ Việt", not left,
           "; ".join(f"{k}: {v}" for k, v in left.items()) if left else "mọi trang sạch", started)


def main():
    ap = argparse.ArgumentParser(description="Kiểm trước khi push")
    ap.add_argument("--du-an", help="dự án chạy smoke (mặc định đọc .du-an-hien-tai)")
    ap.add_argument("--khong-chay-that", action="store_true", help="bỏ phần chạy smoke trên trang thật")
    ap.add_argument("--giu", action="store_true", help="giữ thư mục tạm để mở trang kết quả")
    a = ap.parse_args()

    head = git("rev-parse", "--short", "HEAD")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    ahead = git("log", "--oneline", f"origin/{branch}..HEAD") if git("rev-parse", "--verify", "-q", f"origin/{branch}") else ""
    dirty = [l for l in git("status", "--porcelain").splitlines() if not l.startswith("??")]
    print(f"Kiểm bản commit {head} (nhánh {branch}); {len(ahead.splitlines())} commit chưa push.")
    for l in ahead.splitlines():
        print("   ", l)
    if dirty:
        print(f"Lưu ý: {len(dirty)} file đã sửa nhưng chưa commit KHÔNG được kiểm và không được push.")

    base = Path(tempfile.mkdtemp(prefix="kiem-truoc-push-"))
    copy = base / "vi"
    copy.mkdir()
    try:
        archive = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=ROOT, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(copy, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(copy)
        for f in (".nguoi-test", ".du-an-hien-tai"):
            if (ROOT / f).exists():
                shutil.copy2(ROOT / f, copy / f)
        static_checks(copy)
        student_upgrade(base)

        if not a.khong_chay_that:
            project = a.du_an or ((ROOT / ".du-an-hien-tai").read_text(encoding="utf-8").strip() if (ROOT / ".du-an-hien-tai").exists() else "")
            pdir = copy / "testing" / project
            print(f"\n2. Smoke thật, dự án {project or '(chưa chọn)'}")
            if not project or not (pdir / "smoke-test.md").exists() or not (pdir / "auto-config.json").exists():
                record("Chạy smoke thật", False, "chưa chọn dự án có smoke-test.md và auto-config.json (dùng --du-an hoặc --khong-chay-that)")
            elif not (ROOT / ".env").exists():
                record("Chạy smoke thật", False, "không có .env (tài khoản đăng nhập); dùng --khong-chay-that nếu máy này không chạy test thật")
            else:
                (copy / ".du-an-hien-tai").write_text(project + "\n", encoding="utf-8")
                en = english_copy(copy, project, base)  # chép trước khi bản Việt sinh thêm kết quả
                shutil.copy2(ROOT / ".env", copy / ".env")
                smoke_run(copy, project, "Tiếng Việt", "vi")
                if en is None:
                    record("[Tiếng Anh] Bộ mẫu", True, f"dự án chưa có evidence/{project}/_src/kiem-truoc-khi-push/en/, bỏ qua bản tiếng Anh")
                else:
                    shutil.copy2(ROOT / ".env", en / ".env")
                    smoke_run(en, project, "Tiếng Anh", "en")
                    english_leftover(en, project)
    except Exception as error:  # noqa: BLE001  (sự cố của chính lệnh kiểm: báo không đạt, không im lặng)
        record("Lệnh kiểm chạy trọn", False, f"{type(error).__name__}: {error}")
    finally:
        for env_file in base.rglob(".env"):
            env_file.unlink()  # tài khoản không nằm lại trong thư mục tạm
        if a.giu:
            print(f"\nGiữ bản sao tạm: {base}")
            print(f"  Trang kết quả: {base / 'vi' / 'testing'} và {base / 'en' / 'testing'} (smoke-ket-qua.html của dự án)")
        else:
            shutil.rmtree(base, ignore_errors=True)

    failed = [r for r in RESULTS if not r[1]]
    total = sum(r[3] for r in RESULTS)
    print(f"\nKẾT QUẢ: {len(RESULTS) - len(failed)}/{len(RESULTS)} mục đạt, {total / 60:.1f} phút.")
    if failed:
        print("KHÔNG NÊN PUSH. Mục không đạt:")
        for name, _, note, _ in failed:
            print(f"  - {name}" + (f": {note}" if note else ""))
        return 1
    print(f"NÊN PUSH: bản {head} qua mọi bước kiểm.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
