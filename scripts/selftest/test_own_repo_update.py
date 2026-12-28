#!/usr/bin/env python3
"""Self-test: a tester who moved to their OWN GitHub repo still gets new versions of the kit.

Why (2026-12-28): the lesson on saving work makes the branch follow the tester's own repo. `git pull`, `repair-kit.py update` and
check-ready.py then all asked that repo and answered "up to date", so the new version never arrived and nothing said so.
Uses throw-away git repos; no network, no browser.
Run: python -X utf8 scripts/selftest/test_own_repo_update.py → RESULT: ALL OK.
"""
import concurrent.futures
import importlib.util
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_update_keeps_project as base  # noqa: E402
from test_update_keeps_project import INDEX, MY_INDEX, MY_ROW, PROJECTS, ROOT, SKILL, TOOL, V2, git, release, text, update, write  # noqa: E402


def load(kit, name):
    """A fresh copy of a kit script, run from that machine's folder."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), kit / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def own_repo_machine(tmp, name, kit_remote="sunny-toolkit"):
    """The tester saved the project, renamed the kit's remote, blocked pushing there and now follows an own repo."""
    maker, kit = base.machine(tmp, name)
    shutil.copy(ROOT / "scripts" / "check-ready.py", kit / "scripts" / "check-ready.py")
    git(kit, "add", "-A"); git(kit, "commit", "-qm", "my project")
    own = tmp / name / "own.git"
    git(tmp, "clone", "-q", "--bare", str(kit), str(own))
    git(kit, "remote", "rename", "origin", kit_remote)
    git(kit, "remote", "set-url", "--push", kit_remote, "DISABLED")
    git(kit, "remote", "add", "origin", str(own)); git(kit, "fetch", "-q", "origin")
    git(kit, "branch", "-q", "-u", "origin/main")
    return maker, kit, own


def find(addresses, followed, antigravity=False, tmp=None):
    """kit_source.find with a pretended git."""
    root = Path(tmp) / ("ag" if antigravity else "cc")
    if antigravity:
        write(root / ".agents/hooks.json", "{}")
    out = "\n".join(f"remote.{n}.url {u}" for n, u in addresses.items())
    return load(ROOT, "kit_source").find(lambda *a: ((0, followed) if followed else (128, "no upstream")) if a[0] == "rev-parse" else (0 if out else 1, out), root)


def part_source(tmp, check, say):
    say("1. Chọn đúng nơi lấy bản mới")
    kit_url, mine = "https://github.com/sunny-nhan-ra/sunny-testing-toolkit.git", "https://github.com/someone/sunny-testing-toolkit.git"
    for name, got, want in (
            ("mới tải về: như trước", find({"origin": kit_url}, "origin/main", tmp=tmp), ("origin", "origin/main")),
            ("đã có repo riêng (trùng tên repo)", find({"origin": mine, "sunny-toolkit": kit_url}, "origin/main", tmp=tmp), ("sunny-toolkit", "sunny-toolkit/main")),
            ("bản Antigravity", find({"origin": mine, "sunny-toolkit": kit_url}, "origin/main", True, tmp), ("sunny-toolkit", "sunny-toolkit/antigravity")),
            ("AI đặt tên khác, địa chỉ ssh", find({"origin": mine, "upstream": "git@github.com:sunny-nhan-ra/sunny-testing-toolkit.git"}, "origin/main", tmp=tmp),
             ("upstream", "upstream/main")),
            ("nhánh chưa nối nhưng còn địa chỉ bộ kit", find({"sunny-toolkit": kit_url}, "", tmp=tmp), ("sunny-toolkit", "sunny-toolkit/main")),
            ("bản riêng không còn địa chỉ bộ kit: theo nhánh", find({"origin": mine}, "origin/main", tmp=tmp), ("origin", "origin/main")),
            ("không nối đâu cả", find({}, "", tmp=tmp), (None, None))):
        check(name, got == want, got)


def part_moved(tmp, check, say):
    say("2. Máy đã chuyển sang repo riêng")
    maker, kit, own = own_repo_machine(tmp, "moved")
    c, o = update(kit)
    check("chưa có bản mới: báo mới nhất", c == 0 and "mới nhất" in o, o)
    write(kit / INDEX, text(kit / INDEX) + "| `modules/web-demo/login.md` | login |\n")
    release(maker, dict(V2, **{TOOL: "x = 2\n"}))
    pushed = git(own, "rev-parse", "main")
    item = load(kit, "check-ready").check_kit_up_to_date()
    check("bước kiểm đầu báo có bản mới (trước đây báo khớp)", item.status == "missing", vars(item))
    c, o = update(kit)
    check("lấy được bản mới", c == 0 and "step four" in text(kit / SKILL) and text(kit / TOOL) == "x = 2\n", o)
    check("dự án còn đủ, cả phần đã lưu và chưa lưu", MY_INDEX in text(kit / INDEX) and "login.md" in text(kit / INDEX) and "`c.md`" in text(kit / INDEX)
          and MY_ROW in text(kit / PROJECTS) and text(kit / "testing/web-demo/test-case.md") == "my test cases\n", text(kit / INDEX))
    check("không đẩy gì lên repo riêng, nhánh vẫn nối repo riêng", git(own, "rev-parse", "main") == pushed
          and git(kit, "rev-parse", "--abbrev-ref", "@{u}") == "origin/main" and "chưa đưa gì lên repo riêng" in o, o)
    check("bước kiểm đầu báo khớp", load(kit, "check-ready").check_kit_up_to_date().status == "ok")
    errors, _ = load(kit, "kiem-bang-chung-srs").kiem_toan_ven()
    check("không báo nhầm bộ kiểm bị sửa sau khi cập nhật", not errors, errors)
    say("3. Bộ kiểm bị sửa thật rồi lưu lại: vẫn phải báo")
    write(kit / TOOL, "x = 2\nloosened = True\n"); git(kit, "commit", "-qam", "loosen")
    errors, _ = load(kit, "kiem-bang-chung-srs").kiem_toan_ven()
    check("báo lỗi, nêu đúng một tệp", len(errors) == 1 and TOOL in errors[0] and "repair-kit" not in errors[0].split("):")[0], errors)


def part_same_place(tmp, check, say):
    say("4. Bản mới và dự án đã lưu cùng thêm dòng một chỗ")
    maker, kit, own = own_repo_machine(tmp, "same-place")
    release(maker, {PROJECTS: base.START[PROJECTS] + "| `sample` | Sample |\n", SKILL: V2[SKILL]})
    c, o = update(kit)
    check("giữ cả hai dòng, không dấu xung đột", c == 0 and MY_ROW in text(kit / PROJECTS) and "`sample`" in text(kit / PROJECTS)
          and "<<<<" not in text(kit / PROJECTS) and "step four" in text(kit / SKILL) and not (kit / ".git/MERGE_HEAD").exists(), o)


def part_lost(tmp, check, say):
    say("5. Không thấy bản mới ở địa chỉ bộ kit")
    maker, kit, own = own_repo_machine(tmp, "lost")
    git(kit, "remote", "set-url", "sunny-toolkit", str(own)); git(kit, "update-ref", "-d", "refs/remotes/sunny-toolkit/main")
    git(own, "branch", "-m", "main", "other")
    c, o = update(kit)
    check("nói rõ, không báo nhầm là mới nhất", c != 0 and "Không thấy bản mới" in o and "đang là bản mới nhất" not in o, o)
    check("bước kiểm đầu không báo khớp", load(kit, "check-ready").check_kit_up_to_date().status == "warn")


def run(part, tmp):
    """One part with its own printed lines, so the parts can run at the same time."""
    lines, fails = [], []

    def check(name, ok, detail=""):
        lines.append(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {str(detail)[-700:]}"))
        if not ok:
            fails.append(name)
    part(tmp, check, lines.append)
    return lines, fails


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tmp, failed = Path(tempfile.mkdtemp(prefix="test-own-repo-")), 0
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for lines, fails in pool.map(lambda part: run(part, tmp), (part_source, part_moved, part_same_place, part_lost)):
                print("\n".join(lines))
                failed += len(fails)
    finally:
        def unlock(fn, path, _):
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        shutil.rmtree(tmp, onerror=unlock)
    print("\nRESULT: " + ("ALL OK" if not failed else f"{failed} FAIL"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
