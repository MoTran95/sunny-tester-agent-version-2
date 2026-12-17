#!/usr/bin/env python3
"""Copy always-on writing rules into the Antigravity rules folder.

Claude Code loads memories/conventions/plain-writing.md through the `@` import line in CLAUDE.md.
Antigravity only loads `.agents/rules/*.md` files whose frontmatter says `trigger: always_on`
(https://antigravity.google/docs/rules.md), so the Antigravity build keeps a copy there.
This script writes that copy. It does nothing in a build without an `.agents/` folder.

    python -X utf8 scripts/sync-agent-rules.py           # write the copy
    python -X utf8 scripts/sync-agent-rules.py --check   # exit 1 if the copy is missing or out of date
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ["memories/conventions/plain-writing.md"]
HEADER = ("---\ntrigger: always_on\n"
          "description: \"Cách viết câu trả lời và tài liệu cho người đọc. Bản chép tự động từ {src}, "
          "sửa ở đó rồi chạy scripts/sync-agent-rules.py\"\n---\n")


def expected(src):
    return HEADER.format(src=src) + (ROOT / src).read_text(encoding="utf-8")


def target(src):
    return ROOT / ".agents" / "rules" / Path(src).name


def main(argv):
    check_only = "--check" in argv
    if not (ROOT / ".agents").is_dir():
        print("Bản này không có thư mục .agents (không phải bản Antigravity): không cần chép.")
        return 0
    bad = []
    for src in SOURCES:
        dst, want = target(src), expected(src)
        have = dst.read_text(encoding="utf-8") if dst.exists() else None
        if have == want:
            continue
        if check_only:
            bad.append(f"{dst.relative_to(ROOT).as_posix()} {'chưa có' if have is None else 'khác bản gốc ' + src}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(want, encoding="utf-8", newline="\n")
            print(f"Đã chép {src} -> {dst.relative_to(ROOT).as_posix()}")
    if bad:
        print("Luật viết của Antigravity chưa khớp bản gốc:\n  - " + "\n  - ".join(bad)
              + "\nSửa: python -X utf8 scripts/sync-agent-rules.py")
        return 1
    if check_only:
        print("Luật viết của Antigravity khớp bản gốc.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
