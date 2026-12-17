#!/usr/bin/env python3
"""Self-test: the writing rules (memories/conventions/plain-writing.md) are loaded on every turn in both apps.

- Claude Code: CLAUDE.md must hold the import line `@memories/conventions/plain-writing.md` on its own line,
  outside code spans and fences (imports inside code are skipped: https://code.claude.com/docs/en/memory).
- Antigravity build (has `.agents/`): `.agents/rules/plain-writing.md` must start with `trigger: always_on`
  and match the source (https://antigravity.google/docs/rules.md: rule files without a valid trigger are discarded;
  24,000 bytes per file).
Also proves the checks catch breakage, on throw-away copies. Run:
    python -X utf8 scripts/selftest/test_plain_writing.py   → prints RESULT: ALL OK when it passes.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = "memories/conventions/plain-writing.md"
IMPORT = "@" + SRC
MAX_BYTES = 8000          # always-on text costs tokens on every turn; Antigravity's hard cap is 24,000 bytes
FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def import_lines(claude_md):
    """Lines that Claude Code treats as an import of SRC (not inside a fenced block, not in backticks)."""
    found, fenced = [], False
    for line in claude_md.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        bare = re.sub(r"`[^`]*`", "", line)
        if re.search(r"(^|\s)" + re.escape(IMPORT) + r"(\s|$)", bare):
            found.append(line)
    return found


def problems(repo):
    """Every reason the rules would not load in this repo copy; empty list = fine."""
    out = []
    src = repo / SRC
    if not src.exists():
        return [f"thiếu {SRC}"]
    size = len(src.read_bytes())
    if size > MAX_BYTES:
        out.append(f"{SRC} dài {size} byte, quá {MAX_BYTES}")
    if not src.read_text(encoding="utf-8").startswith("# "):
        out.append(f"{SRC} không bắt đầu bằng tiêu đề '# '")
    claude = repo / "CLAUDE.md"
    if claude.exists() and not import_lines(claude.read_text(encoding="utf-8")):
        out.append(f"CLAUDE.md không có dòng nạp {IMPORT} (ngoài khối code)")
    if (repo / ".agents").is_dir():
        r = subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "sync-agent-rules.py"), "--check"],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            out.append("bản Antigravity: " + r.stdout.strip().splitlines()[-1])
        rule = repo / ".agents" / "rules" / Path(SRC).name
        if rule.exists():
            head = rule.read_text(encoding="utf-8").split("---")
            if len(head) < 3 or "trigger: always_on" not in head[1]:
                out.append("bản Antigravity: thiếu 'trigger: always_on' ở đầu tệp luật")
    return out


def copy_repo(tmp, antigravity=False):
    repo = Path(tempfile.mkdtemp(dir=tmp))
    (repo / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "sync-agent-rules.py", repo / "scripts")
    (repo / SRC).parent.mkdir(parents=True)
    shutil.copy(ROOT / SRC, repo / SRC)
    if (ROOT / "CLAUDE.md").exists():
        shutil.copy(ROOT / "CLAUDE.md", repo / "CLAUDE.md")
    if antigravity:
        (repo / ".agents").mkdir()
        subprocess.run([sys.executable, "-X", "utf8", str(repo / "scripts" / "sync-agent-rules.py")],
                       check=True, capture_output=True)
    return repo


def main():
    print("1. Repo này")
    p = problems(ROOT)
    check("luật viết được nạp ở mọi lượt", not p, "; ".join(p))

    with tempfile.TemporaryDirectory() as tmp:
        print("2. Bộ kiểm bắt được chỗ hỏng (bản sao tạm)")
        if (ROOT / "CLAUDE.md").exists():
            r = copy_repo(tmp)
            c = r / "CLAUDE.md"
            c.write_text(c.read_text(encoding="utf-8").replace(IMPORT, "`" + IMPORT + "`"), encoding="utf-8")
            check("dòng nạp bị bọc trong `...` thì báo lỗi", bool(problems(r)))
            c.write_text("\n".join(l for l in c.read_text(encoding="utf-8").splitlines() if IMPORT not in l), encoding="utf-8")
            check("mất dòng nạp thì báo lỗi", bool(problems(r)))
        r = copy_repo(tmp)
        (r / SRC).write_text("# x\n" + "a" * (MAX_BYTES + 10), encoding="utf-8")
        check("tệp luật quá dài thì báo lỗi", bool(problems(r)))

        print("3. Bản Antigravity (bản sao tạm có .agents/)")
        r = copy_repo(tmp, antigravity=True)
        check("chép xong thì khớp", not problems(r), "; ".join(problems(r)))
        rule = r / ".agents" / "rules" / Path(SRC).name
        check("tệp luật có trigger: always_on", rule.read_text(encoding="utf-8").startswith("---\ntrigger: always_on\n"))
        (r / SRC).write_text((r / SRC).read_text(encoding="utf-8") + "\n13. Quy tắc mới.\n", encoding="utf-8")
        check("sửa bản gốc mà chưa chép thì báo lỗi", bool(problems(r)))
        subprocess.run([sys.executable, "-X", "utf8", str(r / "scripts" / "sync-agent-rules.py")], check=True, capture_output=True)
        rule.write_text(rule.read_text(encoding="utf-8").replace("trigger: always_on", "trigger: manual"), encoding="utf-8")
        check("đổi trigger khác always_on thì báo lỗi", bool(problems(r)))

    print("RESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL: " + ", ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
