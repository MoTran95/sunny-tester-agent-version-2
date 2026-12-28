#!/usr/bin/env python3
"""Self-test: `repair-kit.py update` brings in the new kit version without losing what the tester already has on the machine.

Why (2026-12-26): creating a project adds lines to memories/MEMORY.md and memories/project/overview.md. When the new version
changed those files too, git refused the update, while check-ready.py stopped every skill until the kit was updated: stuck.
Uses throw-away git repos with their own fake "GitHub"; no network, no browser.
Run: python -X utf8 scripts/selftest/test_update_keeps_project.py → RESULT: ALL OK.
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
INDEX, PROJECTS, SKILL, TOOL = "memories/MEMORY.md", "memories/project/overview.md", ".claude/skills/demo/SKILL.md", "scripts/chup-thao-tac.py"
START = {INDEX: "# Index\n\n| File | When |\n|---|---|\n| `a.md` | always |\n| `b.md` | bugs |\n\nEnd of the shared part.\n",
         PROJECTS: "# Projects\n\nIntro line.\n\nMore text.\n\n| Slug | Name |\n|---|---|\n",
         SKILL: "# Demo\nstep one\nstep two\nstep three\n", TOOL: "x = 1\n", "docs/guide.md": "guide\n", "docs/guide.html": "<p>guide</p>\n",
         ".gitignore": ".kit-repair/\n.kit-repairs.json\n__pycache__/\n.nguoi-test\n"}
MY_INDEX = "\n## Project `web-demo`\n| File | When |\n|---|---|\n| `modules/web-demo/overview.md` | first |\n"
MY_ROW = "| `web-demo` | Web Demo |\n"


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {str(detail)[-700:]}"))
    if not ok:
        FAILS.append(name)


def git(cwd, *a):
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *a], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r.stdout.strip()


def text(p):
    return p.read_bytes().decode("utf-8").replace("\r\n", "\n")


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding="utf-8", newline="\n")


def update(kit, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.test", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.test")
    r = subprocess.run([sys.executable, "-X", "utf8", str(kit / "scripts" / "repair-kit.py"), "update", *args], cwd=kit, capture_output=True,
                       text=True, encoding="utf-8", stdin=subprocess.DEVNULL, env=env)
    return r.returncode, r.stdout + r.stderr


def snapshot(kit):
    return {p.relative_to(kit).as_posix(): p.read_bytes() for p in kit.rglob("*")
            if p.is_file() and not {".git", ".kit-repair", "__pycache__"} & set(p.relative_to(kit).parts)}


def machine(tmp, name, crlf="false"):
    """A tester's machine: version 1 of the kit, one project created, own name saved. Then the maker releases version 2."""
    maker, kit = tmp / name / "maker", tmp / name / "kit"
    for f in ("repair-kit.py", "kit_source.py", "kiem-bang-chung-srs.py", "hook-kiem.py", "_venv.py"):
        (maker / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "scripts" / f, maker / "scripts" / f)
    for f, s in START.items():
        write(maker / f, s)
    git(maker, "init", "-q", "-b", "main"); git(maker, "config", "core.autocrlf", "false")
    git(maker, "add", "-A"); git(maker, "commit", "-qm", "v1")
    git(tmp / name, "-c", f"core.autocrlf={crlf}", "clone", "-q", str(maker), "kit")
    git(kit, "config", "core.autocrlf", crlf)
    write(kit / INDEX, text(kit / INDEX) + MY_INDEX); write(kit / PROJECTS, text(kit / PROJECTS) + MY_ROW)
    write(kit / "testing/web-demo/test-case.md", "my test cases\n"); write(kit / ".nguoi-test", "Lan\n")
    return maker, kit


def release(maker, changes):
    for f, s in changes.items():
        write(maker / f, s)
    git(maker, "add", "-A"); git(maker, "commit", "-qm", "v2")


V2 = {INDEX: START[INDEX].replace("| `b.md` | bugs |\n", "| `b.md` | bugs |\n| `c.md` | new rule |\n"),
      PROJECTS: START[PROJECTS].replace("Intro line.", "Intro line, 12 skills."), SKILL: START[SKILL] + "step four\n"}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tmp = Path(tempfile.mkdtemp(prefix="test-update-"))
    try:
        for crlf in ("false", "true"):
            print(f"1. Máy đã tạo dự án, bản mới sửa cùng tệp chung (core.autocrlf={crlf})")
            maker, kit = machine(tmp, f"normal-{crlf}", crlf)
            release(maker, V2)
            c, o = update(kit)
            check("cập nhật được", c == 0 and "step four" in text(kit / SKILL), o)
            check("mục lục có cả phần mới và phần dự án", "`c.md`" in text(kit / INDEX) and MY_INDEX in text(kit / INDEX), text(kit / INDEX))
            check("bảng dự án có cả phần mới và dòng dự án", "12 skills" in text(kit / PROJECTS) and MY_ROW in text(kit / PROJECTS), text(kit / PROJECTS))
            check("tệp dự án, tên người test còn nguyên", text(kit / "testing/web-demo/test-case.md") == "my test cases\n" and text(kit / ".nguoi-test") == "Lan\n")
            check("nói rõ đã giữ phần nào", INDEX in o and "Giữ nguyên phần bạn đã thêm" in o, o)
            check("chỉ còn đúng phần của người test là khác bản mới", git(kit, "diff", "--numstat").split() == ["5", "0", INDEX, "1", "0", PROJECTS],
                  git(kit, "diff", "--numstat"))
            before = snapshot(kit)
            c, o = update(kit)
            check("chạy lần hai: báo mới nhất, không đổi gì", c == 0 and "mới nhất" in o and snapshot(kit) == before, o)

        print("2. Hai bên cùng thêm dòng vào một chỗ của bảng dùng chung: giữ cả hai")
        maker, kit = machine(tmp, "lists")
        release(maker, {PROJECTS: START[PROJECTS] + "| `sample` | Sample |\n"})
        c, o = update(kit)
        check("có đủ hai dòng, không có dấu xung đột", c == 0 and MY_ROW in text(kit / PROJECTS) and "`sample`" in text(kit / PROJECTS) and "<<<<" not in text(kit / PROJECTS), o)

        print("3. Người test và bản mới cùng sửa một dòng: không tự quyết")
        maker, kit = machine(tmp, "clash")
        write(kit / SKILL, START[SKILL].replace("step two", "step two of mine"))
        release(maker, dict(V2, **{SKILL: START[SKILL].replace("step two", "step two improved")}))
        before, head = snapshot(kit), git(kit, "rev-parse", "HEAD")
        c, o = update(kit)
        check("dừng, nêu đúng tệp và hai cách chọn", c != 0 and SKILL in o and "--take-new" in o and INDEX not in o.split("ở: ")[1].split("\n")[0], o)
        check("mọi tệp y như trước, vẫn ở bản cũ", snapshot(kit) == before and git(kit, "rev-parse", "HEAD") == head)
        c, o = update(kit, "--take-new")
        saved = [p for p in (kit / ".kit-repair/update-backup").rglob("SKILL.md") if "of mine" in text(p)]
        check("người test chọn bản mới: dùng bản mới, bản của họ được cất", c == 0 and "improved" in text(kit / SKILL) and saved and "update-backup" in o, o)
        check("phần dự án vẫn được gộp", MY_INDEX in text(kit / INDEX) and MY_ROW in text(kit / PROJECTS))

        print("4. Bộ kiểm bị sửa thẳng không được gộp lén vào bản mới")
        maker, kit = machine(tmp, "guarded")
        base = "x = 1\n" + "".join(f"line{i} = {i}\n" for i in range(9))
        release(maker, {TOOL: base}); update(kit)
        write(kit / TOOL, base + "loosened = True\n")
        release(maker, {TOOL: "# new\n" + base})
        c, o = update(kit)
        check("dừng và nêu tên tệp", c != 0 and TOOL in o and "loosened" in text(kit / TOOL), o)
        write(kit / TOOL, "# new\n" + base)
        c, o = update(kit)
        check("đã giống hệt bản mới thì đi tiếp", c == 0 and not git(kit, "diff", "--name-only", "--", TOOL), o)

        print("5. Người test đã commit dự án")
        maker, kit = machine(tmp, "committed")
        git(kit, "add", "-A"); git(kit, "commit", "-qm", "my project")
        write(kit / INDEX, text(kit / INDEX) + "| `modules/web-demo/login.md` | login |\n")
        release(maker, V2)
        c, o = update(kit)
        check("gộp được, đủ cả phần commit và chưa commit", c == 0 and "`c.md`" in text(kit / INDEX) and MY_INDEX in text(kit / INDEX)
              and "login.md" in text(kit / INDEX) and "step four" in text(kit / SKILL) and MY_ROW in text(kit / PROJECTS), o)
        write(kit / SKILL, text(kit / SKILL).replace("step two", "step two of mine")); git(kit, "commit", "-qam", "my skill")
        write(kit / INDEX, text(kit / INDEX) + "| `modules/web-demo/cart.md` | cart |\n")
        release(maker, {SKILL: text(maker / SKILL).replace("step two", "step two improved"), INDEX: text(maker / INDEX).replace("always", "every time")})
        before, head = snapshot(kit), git(kit, "rev-parse", "HEAD")
        c, o = update(kit)
        check("commit trùng chỗ: dừng, mọi thứ y như trước", c != 0 and SKILL in o and snapshot(kit) == before and git(kit, "rev-parse", "HEAD") == head
              and not (kit / ".git/MERGE_HEAD").exists(), o)

        print("6. Không lấy được bản mới")
        maker, kit = machine(tmp, "blocked")
        write(kit / "docs/new.md", "mine\n"); release(maker, dict(V2, **{"docs/new.md": "theirs\n"}))
        before = snapshot(kit)
        c, o = update(kit)
        check("tệp chưa theo dõi trùng tên: không ghi đè", c != 0 and snapshot(kit) == before, o)
        git(kit, "remote", "set-url", "origin", str(tmp / "nowhere"))
        c, o = update(kit)
        check("mất kết nối: báo lời thường, không đổi gì", c != 0 and "Không tải được bản mới" in o and snapshot(kit) == before, o)
    finally:
        def unlock(fn, path, _):
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        shutil.rmtree(tmp, onerror=unlock)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
