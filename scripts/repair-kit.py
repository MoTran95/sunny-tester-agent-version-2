#!/usr/bin/env python3
"""Repair the kit on THIS machine: the AI prepares and proves the fix, the tester approves it. Nobody has to wait for the kit maker.

Why a tool and not a plain edit: the checkers stop the AI from writing wrong things, so the AI must never loosen them on its
own (the hook blocks direct edits). A real kit bug still has to be fixable by the tester. So a repair is accepted only when
  1. a small test page/file, with no project data, FAILS on the current kit and PASSES on the repaired copy,
  2. every self-test of the kit still passes on the repaired copy,
  3. the tester (not the AI) double-clicks the approve-repair file that `check` makes (it runs `apply`) and types the confirmation.
The approved content is recorded by sha256 in .kit-repairs.json; the integrity check then accepts exactly that content.

Commands (repo root; Mac: python3):
    python -X utf8 scripts/repair-kit.py start scripts/chup-thao-tac.py --reason "<what goes wrong, in plain words>"
    python -X utf8 scripts/repair-kit.py check r1      # AI: after editing .kit-repair/r1/new/... and .kit-repair/r1/test.py
    python -X utf8 scripts/repair-kit.py show r1       # diff + check result
    python -X utf8 scripts/repair-kit.py apply r1      # TESTER ONLY (approve-repair file)
    python -X utf8 scripts/repair-kit.py undo r1       # back to the original (or: undo all)
    python -X utf8 scripts/repair-kit.py status
    python -X utf8 scripts/repair-kit.py update        # new version from GitHub; keeps the tester's own changes and repairs still needed
    python -X utf8 scripts/repair-kit.py update --take-new   # TESTER decides: where both changed the same lines, use the new version
Guide for the AI: memories/conventions/kit-repair.md. Drafts and record stay on this machine (not committed).
"""
import argparse
import concurrent.futures
import datetime
import difflib
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kit_source  # noqa: E402

DRAFTS = ROOT / ".kit-repair"
RECORD = ROOT / ".kit-repairs.json"
# The lock itself. Repairing these on a machine would let any later edit through, so they change only through git pull.
# The reason is read by someone who has never coded: refuse code words, file names, function names.
JARGON = re.compile(r"[<>{}\[\]=;`_]|\w\(\)|\.(py|js|json|css|html?|md)\b|\b(css|dom|html|javascript|script|overflow|element|function|"
                    r"regex|null|undefined|node|shadow root|bounding|parse|render|selector|exception|timeout|hook)\b", re.I)
LOCKED = {"scripts/hook-kiem.py", "scripts/hook-kiem.sh", "scripts/repair-kit.py", "scripts/kit_source.py", ".claude/settings.json", ".agents/hooks.json",
          ".githooks/pre-commit"}
# Shared lists where every project adds its own lines (tao-du-an.py): when both sides add lines at the same place, keep both.
LISTS = {"memories/MEMORY.md", "memories/project/overview.md", ".env.example"}
CONFIRM = "dong y"
PY = "python" if sys.platform == "win32" else "python3"
TEST_TEMPLATE = '''#!/usr/bin/env python3
"""Proof for this repair: must FAIL (exit 1) on the current kit and PASS (exit 0) on the repaired copy.

KIT_DIR is the copy of the kit to test. Build a tiny neutral page or file that shows the bug; no project name, address,
account or real data. Model to follow: scripts/selftest/test_visible_text_frameworks.py.
"""
import os
import sys
from pathlib import Path

KIT = Path(os.environ["KIT_DIR"])

sys.exit("chưa viết bài thử")   # replace this line with the real test
'''

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def sha(path):
    """sha256 of the text with LF line ends (Windows checkouts may use CRLF)."""
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(*args, raw=False):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)
    return r.returncode, r.stdout if raw else (r.stdout + r.stderr).decode("utf-8", "replace").strip()


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def approved():
    """{file: sha256} of every repair the tester approved on this machine. Read by kiem-bang-chung-srs.py."""
    return {f: h for r in load_json(RECORD, {}).get("repairs", {}).values() for f, h in r["files"].items() if f not in LOCKED}


def kit_files():
    spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.danh_sach_bo_kiem(ROOT)


def draft(rid):
    d = DRAFTS / rid
    if not (d / "meta.json").exists():
        sys.exit(f"LỖI: không có bản sửa {rid}. Xem: {PY} -X utf8 scripts/repair-kit.py status")
    return d, load_json(d / "meta.json", {})


def upstream_changed(files):
    """Files among `files` that a newer version on GitHub already changes; None = could not ask GitHub."""
    remote, new = kit_source.find(git)
    if not remote or git("fetch", "--quiet", remote)[0] != 0 or git("rev-parse", "-q", "--verify", new)[0] != 0:
        return None
    return [x for x in git("diff", "--name-only", f"HEAD...{new}", "--", *files)[1].splitlines() if x]


# ---------------------------------------------------------------- start
def start(files, reason, skip_update):
    bad = JARGON.search(reason)
    if bad or len(reason.split()) < 4:
        sys.exit("LỖI: --reason là câu người chưa biết code sẽ đọc khi đồng ý. Viết điều họ nhìn thấy, ví dụ: \"Ảnh trang có chữ nhưng bộ kit "
                 "không chép được chữ nào\"." + (f" Bỏ chữ kỹ thuật: {bad.group(0)}" if bad else ""))
    files = [Path(f).as_posix().removeprefix("./") for f in files]
    known = kit_files()
    for f in files:
        if f in LOCKED:
            sys.exit(f"LỖI: {f} là phần khóa của bộ kit, không sửa trên máy được. Lấy bản mới: {PY} -X utf8 scripts/repair-kit.py update")
        if not (ROOT / f).is_file():
            sys.exit(f"LỖI: không có tệp {f}")
        if f not in known:
            sys.exit(f"{f} không nằm trong bộ kiểm: sửa thẳng tệp đó được, không cần lệnh này.")
    newer = upstream_changed(files)
    if newer and not skip_update:
        sys.exit(f"DỪNG: bản mới trên GitHub đã sửa {', '.join(newer)}. Cập nhật trước rồi thử lại việc đang làm: "
                 f"{PY} -X utf8 scripts/repair-kit.py update\nCập nhật rồi mà vẫn lỗi thì chạy lại lệnh start.")
    if newer is None:
        print("NHẮC: chưa hỏi được GitHub (mất mạng hoặc nhánh chưa nối), không biết đã có bản sửa sẵn chưa.")
    used = [int(p.name[1:]) for p in DRAFTS.glob("r*") if p.name[1:].isdigit()] if DRAFTS.exists() else []
    used += [int(k[1:]) for k in load_json(RECORD, {}).get("repairs", {}) if k[1:].isdigit()]
    rid = f"r{max(used, default=0) + 1}"
    d = DRAFTS / rid
    for f in files:
        (d / "new" / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, d / "new" / f)
    (d / "test.py").write_text(TEST_TEMPLATE, encoding="utf-8", newline="\n")
    save_json(d / "meta.json", {"id": rid, "reason": reason, "base": {f: sha(ROOT / f) for f in files},
                                "created": datetime.datetime.now().isoformat(timespec="minutes")})
    print(f"Đã tạo bản nháp {rid}.\n1. Viết bài thử: .kit-repair/{rid}/test.py\n2. Sửa bản chép (dùng công cụ sửa tệp, không dùng lệnh): "
          + ", ".join(f".kit-repair/{rid}/new/{f}" for f in files)
          + f"\n3. Chạy: {PY} -X utf8 scripts/repair-kit.py check {rid}")


# ---------------------------------------------------------------- check
def kit_copy(dest, overlay=None):
    """Throw-away copy of the committed kit plus repairs already in use; no project data that is not committed, no .env."""
    code, data = git("archive", "HEAD", raw=True)
    if code != 0:
        sys.exit("LỖI: thư mục bộ kit không phải bản git, không chép ra để thử được.")
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(dest, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(dest)
    for f in approved():
        shutil.copy(ROOT / f, dest / f)
    if overlay:
        for f in overlay["files"]:
            shutil.copy(overlay["dir"] / f, dest / f)


def test_python():
    sys.path.insert(0, str(ROOT / "scripts"))
    import _venv
    found = _venv.venv_pythons()
    return str(found[0]) if found else sys.executable


def run_test(script, kit, timeout=600):
    env = dict(os.environ, KIT_DIR=str(kit), KIEM_BAN_SAO_HEAD="1", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([test_python(), "-X", "utf8", str(script)], cwd=kit, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return 124, f"quá {timeout} giây"


def run_selftests(kit, names):
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        return dict(zip(names, pool.map(lambda n: run_test(kit / "scripts" / "selftest" / n, kit), names)))


def tail(text, n=6):
    return "\n      ".join(text.splitlines()[-n:])


def check(rid):
    d, meta = draft(rid)
    files = list(meta["base"])
    moved = [f for f in files if sha(ROOT / f) != meta["base"][f]]
    if moved:
        sys.exit(f"LỖI: {', '.join(moved)} trong bộ kit đã đổi từ lúc tạo {rid} (vừa cập nhật?). Tạo lại bằng lệnh start.")
    changed = [f for f in files if sha(d / "new" / f) != meta["base"][f]]
    problems = [] if changed else [f"chưa sửa gì trong .kit-repair/{rid}/new/"]
    tmp = Path(tempfile.mkdtemp(prefix="repair-kit-"))
    try:
        old, new = tmp / "old", tmp / "new"
        old.mkdir(), new.mkdir()
        kit_copy(old)
        kit_copy(new, {"dir": d / "new", "files": files})
        for f in files:
            if f.endswith(".py"):
                try:
                    compile((new / f).read_text(encoding="utf-8"), f, "exec")
                except SyntaxError as e:
                    problems.append(f"{f} sai cú pháp: {e}")
        code_old, out_old = run_test(d / "test.py", old)
        code_new, out_new = run_test(d / "test.py", new)
        print(f"Bài thử trên bộ kit hiện tại: {'trượt (đúng, đã thấy lỗi)' if code_old == 1 else f'mã {code_old}'}")
        print(f"Bài thử trên bản đã sửa: {'qua' if code_new == 0 else f'mã {code_new}'}")
        if code_old != 1:
            problems.append("bài thử không trượt trên bộ kit hiện tại (phải thoát mã 1), nên chưa chứng minh bộ kit có lỗi. "
                            f"Có thể lỗi nằm ở nội dung mình viết chứ không ở bộ kit:\n      {tail(out_old)}")
        if code_new != 0:
            problems.append(f"bài thử chưa qua trên bản đã sửa:\n      {tail(out_new)}")
        if not problems:   # long part only when the repair itself is proven
            # the longest one first, so it runs alongside the short ones instead of after them
            names = ["run_selftest.py"] + sorted(p.name for p in (new / "scripts" / "selftest").glob("test_*.py"))
            names = [n for n in names if (new / "scripts" / "selftest" / n).exists()]
            print(f"Đang chạy {len(names)} bài tự kiểm của bộ kit trên bản đã sửa (vài phút)…", flush=True)
            bad = {n: o for n, (c, o) in run_selftests(new, names).items() if c != 0}
            before = {n for n, (c, _) in run_selftests(old, list(bad)).items() if c != 0} if bad else set()
            for n in sorted(before):   # already failing on this machine without the repair: not caused by it
                print(f"NHẮC: {n} đã trượt từ trước khi sửa trên máy này, không tính cho bản sửa.")
            problems += [f"bài tự kiểm {n} hỏng vì bản sửa:\n      {tail(o)}" for n, o in bad.items() if n not in before]
            print(f"Bài tự kiểm: {len(names) - len(bad)}/{len(names)} qua")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    save_json(d / "result.json", {"ok": not problems, "files": {f: sha(d / "new" / f) for f in files}, "test": sha(d / "test.py")})
    if problems:
        print("\n".join("LỖI  " + p for p in problems))
        print(f"Kết quả kiểm bản sửa {rid}: CHƯA ĐẠT")
        return 1
    f = write_approve_file(rid)
    print(f"Kết quả kiểm bản sửa {rid}: ĐẠT\nViệc của AI: giải thích cho người chưa biết code (memories/conventions/kit-repair.md bước 6), mở "
          f"thư mục {f.parent.relative_to(ROOT)} cho họ. Việc của người dùng: bấm đúp {f.name} rồi gõ {CONFIRM}.")
    return 0


def write_approve_file(rid):
    """A file the tester double-clicks to read the summary and agree: no terminal to open, no command to copy."""
    if sys.platform == "win32":
        f = DRAFTS / rid / "approve-repair.bat"
        text = (f'@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0..\\.."\r\n"{sys.executable}" -X utf8 scripts\\repair-kit.py apply {rid} '
                "& echo. & echo Nhấn phím bất kỳ để đóng cửa sổ này. & pause >nul & exit\r\n")   # one line: `apply` deletes this file
    else:
        f = DRAFTS / rid / "approve-repair.command"
        text = f'#!/bin/sh\ncd "$(dirname "$0")/../.."\n"{sys.executable}" -X utf8 scripts/repair-kit.py apply {rid}\necho\nprintf "Nhấn Enter để đóng. "; read _\n'
    f.write_bytes(text.encode("utf-8"))
    f.chmod(0o755)
    return f


# ---------------------------------------------------------------- show / apply / undo / status
def diff(rid):
    d, meta = draft(rid)
    out = []
    for f in meta["base"]:
        a, b = ((p / f).read_text(encoding="utf-8").splitlines() for p in (ROOT, d / "new"))
        out += difflib.unified_diff(a, b, f"hiện tại/{f}", f"sửa/{f}", lineterm="", n=2)
    return out


def proven(d, meta):
    res = load_json(d / "result.json", {})
    return bool(res.get("ok")) and res.get("test") == sha(d / "test.py") and \
        res.get("files") == {f: sha(d / "new" / f) for f in meta["base"]}


def show(rid):
    d, meta = draft(rid)
    print("\n".join(diff(rid)))
    print(f"\nLý do: {meta['reason']}\nĐã kiểm đạt với đúng nội dung này: {'có' if proven(d, meta) else 'CHƯA'}")


def install(rid, reason, src, base, test):
    """Copy approved content into the kit and record it."""
    rec = load_json(RECORD, {})
    keep = DRAFTS / "applied" / rid
    if Path(src) != keep / "new":
        shutil.rmtree(keep, ignore_errors=True)
        shutil.copytree(src, keep / "new")
        shutil.copy(test, keep / "test.py")
    for f in base:
        shutil.copy(keep / "new" / f, ROOT / f)
    rec.setdefault("repairs", {})[rid] = {"reason": reason, "base": base, "files": {f: sha(ROOT / f) for f in base},
                                          "approved": datetime.datetime.now().isoformat(timespec="minutes")}
    save_json(RECORD, rec)


def apply(rid):
    if not sys.stdin.isatty():
        sys.exit("DỪNG: bước này người dùng phải tự chạy trong cửa sổ terminal và gõ xác nhận. AI không chạy thay được.")
    d, meta = draft(rid)
    if not proven(d, meta):
        sys.exit(f"DỪNG: bản sửa {rid} chưa được kiểm đạt, hoặc đã bị sửa thêm sau khi kiểm. Nhờ AI chạy lại bước check.")
    if any(sha(ROOT / f) != h for f, h in meta["base"].items()):
        sys.exit("DỪNG: bộ kit đã đổi từ lúc tạo bản sửa. Nhờ AI làm lại từ bước start.")
    clash = [k for k, r in load_json(RECORD, {}).get("repairs", {}).items() if set(r["files"]) & set(meta["base"])]
    print(f"SỬA BỘ KIT TRÊN MÁY NÀY\n\n  Bạn đang gặp: {meta['reason']}\n"
          "  Đã thử: bộ kit cũ vẫn bị lỗi này, bản sửa hết lỗi, các phần khác vẫn chạy như trước.\n"
          "  Ảnh hưởng: chỉ đổi bộ kit trên máy này. Tài liệu, test case, bug của bạn không bị đụng tới.\n"
          "  Muốn bỏ sau này: nhắn AI \"Bỏ bản sửa, trả lại như cũ.\"\n")
    try:
        answer = input(f"Đồng ý thì gõ {CONFIRM} rồi nhấn Enter. Không đồng ý thì chỉ nhấn Enter: ").strip().lower()
    except EOFError:
        answer = ""
    if answer not in (CONFIRM, "đồng ý"):
        sys.exit("\nĐã hủy, bộ kit chưa đổi gì.")
    rec = load_json(RECORD, {})
    for k in clash:   # built on top of an earlier repair of the same file: the new content already contains it
        old = rec["repairs"].pop(k)
        meta["base"] = {f: old["base"].get(f, h) for f, h in meta["base"].items()}
        for f, h in old["files"].items():
            if f not in meta["base"]:
                rec["repairs"][k] = {**old, "files": {f: h}, "base": {f: old["base"][f]}}
    save_json(RECORD, rec)
    install(rid, meta["reason"], d / "new", meta["base"], d / "test.py")
    shutil.rmtree(d, ignore_errors=True)
    print("\nĐã áp dụng. Quay lại khung chat, nhắn AI: \"Mình đã đồng ý, bạn làm tiếp đi.\"")


def undo(which):
    rec = load_json(RECORD, {})
    ids = list(rec.get("repairs", {})) if which == "all" else [which]
    for rid in ids:
        r = rec.get("repairs", {}).get(rid)
        if not r:
            sys.exit(f"Không có bản sửa {rid} đang dùng.")
        for f, h in r["files"].items():
            if (ROOT / f).exists() and sha(ROOT / f) != h:
                sys.exit(f"DỪNG: {f} khác nội dung đã duyệt, không tự ghi đè. Xem: git diff -- {f}")
            code, out = git("checkout", "HEAD", "--", f)
            if code != 0:
                sys.exit(f"LỖI: không trả lại được {f}: {out}")
        del rec["repairs"][rid]
        save_json(RECORD, rec)
        print(f"Đã bỏ bản sửa {rid}, trả lại bản gốc: {', '.join(r['files'])}")
    if not ids:
        print("Không có bản sửa nào đang dùng.")


def status():
    rec = load_json(RECORD, {}).get("repairs", {})
    for rid, r in rec.items():
        same = all((ROOT / f).exists() and sha(ROOT / f) == h for f, h in r["files"].items())
        print(f"{rid}  đang dùng từ {r['approved']}: {r['reason']} ({', '.join(r['files'])})" + ("" if same else "  ! nội dung khác bản đã duyệt"))
    for m in sorted(DRAFTS.glob("r*/meta.json")) if DRAFTS.exists() else []:
        meta = load_json(m, {})
        print(f"{meta['id']}  bản nháp{', đã kiểm đạt, chờ người dùng áp dụng' if proven(m.parent, meta) else ''}: {meta['reason']}")
    if not rec and not list(DRAFTS.glob("r*/meta.json")):
        print("Bộ kit đang là bản gốc, không có bản sửa riêng.")


def lf(data):
    return data.replace(b"\r\n", b"\n")


def merge_text(base, new, mine, union=False):
    """3-way merge of one file. (merged bytes, True) or (None, False) when both sides changed the same lines."""
    if lf(mine) == lf(new):
        return new, True
    with tempfile.TemporaryDirectory(prefix="repair-kit-", ignore_cleanup_errors=True) as t:
        paths = [Path(t) / n for n in ("new", "base", "mine")]
        for p, data in zip(paths, (new, base, mine)):
            p.write_bytes(lf(data))
        r = subprocess.run(["git", "merge-file", "-p", *(["--union"] if union else []), *map(str, paths)], capture_output=True)
    if r.returncode != 0:
        return None, False
    return (r.stdout.replace(b"\n", b"\r\n") if b"\r\n" in new else r.stdout), True


def names(*args):
    return {x for x in git("-c", "core.quotepath=false", "diff", "--name-only", "-z", *args, raw=True)[1].decode("utf-8", "replace").split("\0") if x}


def join_lists(files):
    """The merge stopped only at the shared lists, where both sides added lines: keep both and finish the merge."""
    if not files or not set(files) <= LISTS:
        return False
    for f in files:
        (c1, base), (c2, mine), (c3, new) = (git("show", f":{n}:{f}", raw=True) for n in (1, 2, 3))
        joined, ok = merge_text(base, new, mine, union=True) if c1 == c2 == c3 == 0 else (None, False)
        if not ok:
            return False
        (ROOT / f).write_bytes(joined)
    return git("add", "--", *files)[0] == 0 and git("commit", "--no-edit", "--quiet")[0] == 0


def pull(take_new):
    """Bring in the new version without losing what the tester changed. Returns 0 = done, 1 = nothing was changed.

    A plain `git pull` refuses as soon as the new version touches a file the tester also has open changes in. That is the
    normal case, not a rare one: creating a project adds lines to the shared lists (LISTS). So: copy those files aside, take
    the new version, merge the tester's lines back. Anything that cannot be merged safely → put everything back and say which file."""
    remote, new = kit_source.find(git)   # not @{u}: the branch may follow the tester's own repo
    if not remote:
        print("Nhánh này chưa nối với GitHub nên không lấy bản mới được.")
        return 1
    if git("rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
        print("Đang có một lần gộp (merge) làm dở từ trước. AI dừng, hỏi người dùng muốn làm nốt hay bỏ, rồi mới cập nhật.")
        return 1
    code, out = git("fetch", "--quiet", remote)
    if code != 0:
        print(f"Không tải được bản mới từ GitHub (mất mạng, hoặc chưa đăng nhập GitHub?): {out}")
        return 1
    if git("rev-parse", "-q", "--verify", new)[0] != 0:
        print(f"Không thấy bản mới của bộ kit ở {new}. AI chạy git remote -v, xem địa chỉ của bộ kit còn đúng không rồi báo người dùng.")
        return 1
    old = git("rev-parse", "HEAD")[1]
    if git("rev-list", "--count", f"HEAD..{new}")[1] == "0":
        print("Bộ kit đang là bản mới nhất.")
        return 0
    own_commits = git("rev-list", "--count", f"{new}..HEAD")[1] != "0"
    both = sorted(names("HEAD") & names(f"HEAD...{new}"))
    mine = {f: (ROOT / f).read_bytes() if (ROOT / f).is_file() else None for f in both}
    base = {f: git("show", f"HEAD:{f}", raw=True) for f in both}
    safe = DRAFTS / "update-backup" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    for f, data in mine.items():
        if data is not None:
            (safe / f).parent.mkdir(parents=True, exist_ok=True)
            (safe / f).write_bytes(data)

    def put_back():
        for f, data in mine.items():
            if data is None:
                (ROOT / f).unlink(missing_ok=True)
            else:
                (ROOT / f).parent.mkdir(parents=True, exist_ok=True)
                (ROOT / f).write_bytes(data)

    if both:
        code, out = git("checkout", "HEAD", "--", *both)
        if code != 0:
            put_back()
            print(f"Chưa lấy bản mới, tệp của bạn còn nguyên: {out}")
            return 1
    code, out = git("merge", "--no-edit" if own_commits else "--ff-only", "--quiet", new)
    clash = sorted(names("--diff-filter=U")) if code != 0 else []
    if code != 0 and not join_lists(clash):
        git("merge", "--abort")
        put_back()
        print("Chưa lấy bản mới, mọi tệp trở lại như trước." + (f" Bạn đã lưu (commit) thay đổi trùng chỗ với bản mới ở: {', '.join(clash)}. "
              "AI dừng, giải thích cho người dùng rồi hỏi giữ phần nào." if clash else f" Git báo: {out}"))
        return 1
    guarded = LOCKED | set(kit_files()) if both else set()
    merged, clash = {}, []
    for f in both:
        now = (ROOT / f).read_bytes() if (ROOT / f).is_file() else None
        if f.endswith(".html") and (ROOT / f).with_suffix(".md").exists():
            continue   # generated page: rebuilt below from its .md
        if now is not None and mine[f] is not None and base[f][0] == 0 and (f not in guarded or lf(mine[f]) == lf(now)):
            result, ok = merge_text(base[f][1], now, mine[f], union=f in LISTS)
            if ok:
                merged[f] = result
                continue
        clash.append(f)
    if clash and not take_new:
        code, out = git("reset", "--keep", old)
        if code != 0:
            print(f"LỖI: không quay về bản cũ được: {out}. Bản của bạn cất ở {safe.relative_to(ROOT).as_posix()}/")
            return 1
        put_back()
        print("Chưa lấy bản mới, mọi tệp trở lại như trước. Bạn và bản mới cùng sửa một chỗ ở: " + ", ".join(clash) + ".\n"
              "AI dừng, nói cho người dùng biết họ đã sửa gì ở đó rồi hỏi: (1) dùng nội dung bản mới, phần họ sửa được cất riêng: "
              f"{PY} -X utf8 scripts/repair-kit.py update --take-new; (2) chưa cập nhật.")
        return 1
    for f, data in merged.items():
        (ROOT / f).write_bytes(data)
    own_repo = git("rev-parse", "--abbrev-ref", "@{u}")
    print(f"Đã lấy bản mới ({git('rev-list', '--count', '--no-merges', old + '..' + new)[1]} lần cập nhật).")
    if own_repo[0] == 0 and own_repo[1] != new:
        print(f"Bản mới lấy từ repo bộ kit ({new}) và đang nằm trên máy này; chưa đưa gì lên repo riêng của người dùng ({own_repo[1]}). "
              "Người dùng nhờ thì mới đưa lên.")
    if merged:
        print("Giữ nguyên phần bạn đã thêm ở: " + ", ".join(merged))
    if clash:
        print(f"Dùng nội dung bản mới ở: {', '.join(clash)}. Bản bạn đã sửa cất ở {safe.relative_to(ROOT).as_posix()}/")
    builder = ROOT / "scripts" / "build_docs.py"
    if builder.exists():
        r = subprocess.run([sys.executable, "-X", "utf8", str(builder), "--all"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("Đã sinh lại các trang HTML." if r.returncode == 0 else
              f"NHẮC: chưa sinh lại được trang HTML, chạy {PY} -X utf8 scripts/build_docs.py --all để xem lý do.")
    return 0


def update(take_new=False):
    """New version, then for each repair: fixed upstream → drop it; file untouched upstream → put the approved content back."""
    rec = load_json(RECORD, {}).get("repairs", {})
    if rec:
        undo("all")
    code = pull(take_new)
    left = []
    for rid, r in rec.items():
        kept = DRAFTS / "applied" / rid
        with tempfile.TemporaryDirectory(prefix="repair-kit-", ignore_cleanup_errors=True) as t:
            kit_copy(Path(t))
            fixed = code == 0 and run_test(kept / "test.py", Path(t))[0] == 0
        if fixed:
            print(f"{rid}: bản mới đã sửa lỗi này, bỏ bản sửa riêng.")
        elif any(not (kept / "new" / f).exists() or sha(kept / "new" / f) != h for f, h in r["files"].items()):
            left.append(rid)
            print(f"{rid}: bản lưu khác nội dung người dùng đã duyệt, không đặt lại. Làm lại từ bước start.")
        elif all((ROOT / f).exists() and sha(ROOT / f) == h for f, h in r["base"].items()):
            install(rid, r["reason"], kept / "new", r["base"], kept / "test.py")
            print(f"{rid}: vẫn cần, đã đặt lại đúng nội dung người dùng đã duyệt.")
        else:
            left.append(rid)
            print(f"{rid}: vẫn còn lỗi nhưng tệp gốc đã đổi. Làm lại từ bước start (tham khảo .kit-repair/applied/{rid}/).")
    if code != 0:
        sys.exit("Bộ kit vẫn ở bản cũ (lý do ở dòng trên).")
    return 1 if left else 0


def main():
    ap = argparse.ArgumentParser(description="Sửa lỗi bộ kit ngay trên máy này, có kiểm và có người dùng đồng ý")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("files", nargs="+")
    s.add_argument("--reason", required=True)
    s.add_argument("--skip-update", action="store_true", help="bản mới trên GitHub có sửa tệp này nhưng không lấy về được")
    for c in ("check", "show", "apply", "undo"):
        sub.add_parser(c).add_argument("id")
    sub.add_parser("status")
    u = sub.add_parser("update")
    u.add_argument("--take-new", action="store_true", help="chỗ người dùng và bản mới cùng sửa: dùng bản mới, bản của họ cất riêng (người dùng quyết)")
    a = ap.parse_args()
    if a.cmd == "start":
        return start(a.files, a.reason, a.skip_update)
    if a.cmd == "status":
        return status()
    if a.cmd == "update":
        return update(a.take_new)
    return globals()[a.cmd](a.id)


if __name__ == "__main__":
    sys.exit(main() or 0)
