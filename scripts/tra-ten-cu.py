#!/usr/bin/env python3
"""Tra và chặn tên hàm/biến tiếng Việt cũ (đã đổi sang tiếng Anh tháng 12/2026; bảng: scripts/ten-cu.json).

Cách dùng (từ gốc repo):
    python -X utf8 scripts/tra-ten-cu.py <tên cũ>            # tên mới là gì, ở file nào
    python -X utf8 scripts/tra-ten-cu.py <file.py> [...]     # dòng nào trong file còn dùng tên cũ (ví dụ script bạn đã tự sửa)
    python -X utf8 scripts/tra-ten-cu.py --kiem [<file.py> ...]  # hook pre-commit: thoát mã 1 nếu code gọi lại tên hàm/hằng cũ

Chỉ báo, không sửa file. Trong file của chính toolkit, mọi tên cũ của file đó đều được báo;
ở --kiem và ở file khác, chỉ báo tên hàm/hằng cũ khi bị gọi `ten(`, định nghĩa `def ten`, import, hoặc hằng viết hoa.
"""
import io
import json
import os
import subprocess
import sys
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = json.load(io.open(os.path.join(ROOT, "scripts", "ten-cu.json"), encoding="utf-8"))
GLOBAL = TABLE["ham_hang"]
PER_FILE = TABLE["theo_file"]


def as_list(v):
    return v if isinstance(v, list) else [v]


def find_old(path, strict):
    """Trả [(dòng, tên cũ, [tên mới])]. strict: chỉ hàm/hằng cũ bị gọi, định nghĩa, import (dùng cho --kiem)."""
    try:
        rel = os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")
    except ValueError:  # khác ổ đĩa
        rel = ""
    own = {} if strict else {k: as_list(v) for k, v in PER_FILE.get(rel, {}).items()}
    try:
        toks = [t for t in tokenize.generate_tokens(io.open(path, encoding="utf-8").readline)
                if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)]
    except (tokenize.TokenError, SyntaxError, UnicodeDecodeError) as e:
        return [(0, f"(không đọc được: {e})", [])]
    hits = []
    for i, t in enumerate(toks):
        if t.type != tokenize.NAME:
            continue
        prev = toks[i - 1].string if i else ""
        nxt = toks[i + 1].string if i + 1 < len(toks) else ""
        if t.string in own and prev != ".":
            hits.append((t.start[0], t.string, own[t.string]))
        elif t.string in GLOBAL:
            called = nxt == "(" or prev in ("def", "class", "import") or (prev == "," and any(x.string == "import" for x in toks[max(0, i - 30):i]))
            if called or (t.string.isupper() and prev != "."):
                hits.append((t.start[0], t.string, GLOBAL[t.string]))
    return hits


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "--kiem":
        files = args[1:] or subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True).stdout.split() or [
            os.path.relpath(os.path.join(d, f), ROOT) for d, _, fs in os.walk(ROOT) for f in fs if f.endswith(".py")]
        files = [f for f in files if f.endswith(".py") and not f.replace("\\", "/").startswith("testing/") and os.path.exists(os.path.join(ROOT, f))]
        bad = [(f, h) for f in files for h in find_old(os.path.join(ROOT, f), True)]
        for f, (line, old, new) in bad:
            print(f"  {f}:{line}: '{old}' là tên cũ, nay là {' / '.join(new)}")
        if bad:
            print(f"Còn {len(bad)} chỗ gọi tên hàm/hằng cũ (bảng scripts/ten-cu.json). Đổi sang tên mới rồi commit lại.")
            return 1
        return 0
    code = 0
    for a in args:
        if a.endswith(".py") and os.path.exists(a):
            hits = find_old(a, False)
            print(f"{a}: {len(hits)} chỗ dùng tên cũ" if hits else f"{a}: không còn tên cũ")
            for line, old, new in hits:
                print(f"  dòng {line}: {old} → {' / '.join(new)}")
            code |= bool(hits)
            continue
        found = [("(hàm/hằng)", GLOBAL[a])] if a in GLOBAL else []
        found += [(f, as_list(m[a])) for f, m in PER_FILE.items() if a in m]
        if not found:
            print(f"{a}: không có trong bảng tên cũ")
            code = 1
        for where, new in found:
            print(f"{a} → {' / '.join(new)}   [{where}]")
    return 1 if code else 0


if __name__ == "__main__":
    sys.exit(main())
