#!/usr/bin/env python3
"""So bản tiếng Anh (bản xuất) với bản gốc tiếng Việt: bug, test case, báo cáo tổng kết.

Cách dùng (từ gốc repo):
    python -X utf8 scripts/so-ban-tieng-anh.py <bản gốc .md> --duong-dan   # in đường dẫn bản Anh + dòng nguồn đặt dưới tiêu đề
    python -X utf8 scripts/so-ban-tieng-anh.py <bản gốc .md> [<bản Anh>]   # so hai bản; thoát mã 1 nếu có lỗi

Bản gốc nhận: testing/<dự-án>/[<tính-năng>/]bug/BUG-nnn.md, testing/<dự-án>/<tính-năng>/test-case.md,
testing/<dự-án>/test-summary-report.md. Bản Anh lưu ở testing/<dự-án>/xuat-ban-en/ (chỗ cụ thể: --duong-dan).
Quy tắc và bảng thuật ngữ (script đọc thẳng các bảng): memories/conventions/xuat-ban-tieng-anh.md.

Kiểm: dòng nguồn khớp bản gốc hiện tại (bản gốc đổi → xuất lại); tên mục và tên cột đúng bảng thuật ngữ, đúng thứ tự;
mỗi bảng đủ số dòng; mã, con số, nội dung `...`, URL, chữ trong ngoặc kép giữ nguyên; link trỏ về cùng tài liệu;
thẻ neo giữ đủ; giá trị đứng riêng (mức độ, ưu tiên, trạng thái, kết quả) đổi đúng từ; số [Giả định: …] = số [Assumption: …];
không còn chữ Việt ngoài ngoặc kép/`...`; không chứa mật khẩu trong .env.
"""
import hashlib
import json
import os
import re
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLOSSARY = os.path.join(ROOT, "memories", "conventions", "xuat-ban-tieng-anh.md")

ID = re.compile(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b")
TICK = re.compile(r"`[^`\n]+`")
URL = re.compile(r"https?://[^\s)<>|`]+")
QUOTE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
NUMBER = re.compile(r"\d+(?:[.,/:]\d+)*%?")
COMMENT = re.compile(r"<!--.*?-->", re.S)
LINK = re.compile(r"\]\(([^)\s]+)\)")
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
TAG = re.compile(r"<[^>\n]+>")
VIETNAMESE_CHARS = re.compile(r"[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.I)
BOLD_START = re.compile(r"^\s*\*\*([^*]+?)\.?\*\*")
NUMBERED = re.compile(r"^(\d+\.\s+)?(.*)$")
STARTS_WITH_VALUE = ("Tần suất",)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def rel(path):
    return os.path.relpath(os.path.abspath(path), ROOT).replace("\\", "/")


def fingerprint(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def glossary():
    """{'Tên mục': {...}, 'Tên cột bảng': {...}, 'Giá trị': {...}} đọc từ các bảng | Bản gốc | Bản tiếng Anh |."""
    out, name = {}, None
    for line in read(GLOSSARY).splitlines():
        if line.startswith("### "):
            name = line[4:].split("(")[0].strip()
            out[name] = {}
        elif name and line.startswith("|") and not re.match(r"^\|[-| :]+\|$", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0] != "Bản gốc":
                out[name][cells[0]] = cells[1]
    return out


# ---- loại tài liệu, đường dẫn ----

def export_path(src):
    parts = rel(src).split("/")
    if len(parts) < 3 or parts[0] != "testing" or "xuat-ban-en" in parts:
        raise SystemExit(f"Bản gốc phải nằm trong testing/<dự-án>/ (không phải xuat-ban-en/): {rel(src)}")
    base = os.path.join(ROOT, "testing", parts[1], "xuat-ban-en")
    name = parts[-1]
    if re.fullmatch(r"BUG-\d+\.md", name) and parts[-2] == "bug" and len(parts) in (4, 5):
        return os.path.join(base, parts[2] if len(parts) == 5 else "chung", name[:-3] + ".en.md")
    if name == "test-case.md" and len(parts) == 4:
        return os.path.join(base, parts[2], "test-case.en.md")
    if name == "test-summary-report.md" and len(parts) == 3:
        return os.path.join(base, "chung", "test-summary-report.en.md")
    raise SystemExit(f"Chưa hỗ trợ xuất tiếng Anh cho {rel(src)} (nhận: bug/BUG-nnn.md, <tính-năng>/test-case.md, test-summary-report.md)")


def original_of(path):
    """Bản .en.md trong xuat-ban-en → bản gốc tương ứng (để link trỏ sang bản Anh vẫn tính là cùng tài liệu)."""
    parts = rel(path).split("/")
    if len(parts) != 5 or parts[0] != "testing" or parts[2] != "xuat-ban-en":
        return path
    proj, sub, name = parts[1], parts[3], parts[4]
    t = os.path.join(ROOT, "testing", proj)
    if re.fullmatch(r"BUG-\d+\.en\.md", name):
        return os.path.join(t, "bug", name[:-6] + ".md") if sub == "chung" else os.path.join(t, sub, "bug", name[:-6] + ".md")
    if name == "test-case.en.md":
        return os.path.join(t, sub, "test-case.md")
    if name == "test-summary-report.en.md":
        return os.path.join(t, "test-summary-report.md")
    return path


def source_line(src):
    return f"<!-- source: {rel(src)} sha256:{fingerprint(src)} (exported from the Vietnamese original; edit the original and re-export) -->"


# ---- đọc cấu trúc ----

def headings(text):
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def sections(text):
    out, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def split_row(line):
    return [c.strip() for c in line.strip()[1:-1].split("|")] if line.strip().endswith("|") else []


def tables(text):
    """[(tiêu đề cột, [dòng, ...])] theo thứ tự xuất hiện."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| :]+\|\s*$", lines[i + 1]):
            head, rows, i = split_row(lines[i]), [], i + 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            out.append((head, rows))
        else:
            i += 1
    return out


def lookup(term, table):
    term = term.strip()
    if term in table:
        return table[term]
    for k, v in table.items():  # tên mục có phần giải thích trong ngoặc ở bản gốc cũ
        if term.startswith(k) or k.startswith(term + " ("):
            return v
    return None


def expected_heading(h, g):
    num, body = NUMBERED.match(h).groups()
    en = lookup(body, g.get("Tên mục", {}))
    return None if en is None else (num or "") + en


def quotes(text):
    return [a or b for a, b in QUOTE.findall(text)]


def strip_for_text(text):
    """Bỏ chú thích, đích link, thẻ, `...`, URL: phần còn lại là chữ người đọc thấy."""
    text = COMMENT.sub(" ", text)
    text = LINK.sub("](…)", text)
    text = TAG.sub(" ", text)
    text = TICK.sub(" ", text)
    return URL.sub(" ", text)


def plain(text):
    return ID.sub(" ", QUOTE.sub(" ", strip_for_text(text)))


def link_targets(text, base_dir):
    out = []
    for t in LINK.findall(COMMENT.sub(" ", text)):
        if re.match(r"^[a-z]+:", t):
            out.append(t)
            continue
        path, _, anchor = t.partition("#")
        full = os.path.normpath(os.path.join(base_dir, path)) if path else "(cùng file)"
        if path:
            full = os.path.normpath(original_of(full))
            full = rel(full)
        out.append(full + ("#" + anchor if anchor else ""))
    return out


def env_passwords():
    path = os.path.join(ROOT, ".env")
    found = {}
    if os.path.exists(path):
        for line in read(path).splitlines():
            m = re.match(r"\s*([A-Z0-9_]*(?:PASSWORD|PASS|MAT_KHAU)[A-Z0-9_]*)\s*=\s*(.*)$", line)
            if m and len(m.group(2).strip().strip('"\'')) >= 4:
                found[m.group(1)] = m.group(2).strip().strip('"\'')
    return found


def team_values(src):
    f = os.path.join(ROOT, "testing", rel(src).split("/")[1], "thang-muc-do-bug.json")
    return (json.loads(read(f)).get("tieng_anh") or {}) if os.path.exists(f) else {}


# ---- so ----

def compare(src, dst):
    vn, en = read(src), read(dst)
    g = glossary()
    values = {**g.get("Giá trị", {}), **team_values(src)}
    columns = g.get("Tên cột bảng", {})
    errors, warnings = [], []

    m = re.search(r"<!-- source: (\S+) sha256:([0-9a-f]+)", en)
    if not m:
        errors.append("thiếu dòng nguồn dưới tiêu đề (lấy bằng --duong-dan)")
    elif m.group(2) != fingerprint(src):
        errors.append("bản gốc đã đổi sau lần xuất: xuất lại bản tiếng Anh từ bản gốc mới (không sửa tay)")

    vn_title = vn.splitlines()[0] if vn else ""
    en_title = en.splitlines()[0] if en else ""
    if not en_title.startswith("# "):
        errors.append("dòng đầu bản Anh phải là tiêu đề `# ...`")
    elif vn_title.startswith("# [") and not en_title.startswith("# ["):
        errors.append("tiêu đề bản Anh thiếu phần `[Module]` như bản gốc")

    expected = []
    for h in headings(vn):
        e = expected_heading(h, g)
        if e is None:
            errors.append(f"mục '{h}' chưa có trong bảng 'Tên mục' của memories/conventions/xuat-ban-tieng-anh.md: thêm vào rồi xuất")
        expected.append(e or "?")
    if headings(en) != expected:
        errors.append(f"tên mục hoặc thứ tự khác bảng thuật ngữ.\n      cần: {expected}\n      đang: {headings(en)}")

    vn_tables, en_tables = tables(COMMENT.sub(" ", vn)), tables(COMMENT.sub(" ", en))
    if len(vn_tables) != len(en_tables):
        errors.append(f"số bảng lệch: bản gốc {len(vn_tables)}, bản Anh {len(en_tables)}")
    for n, ((vh, vrows), (eh, erows)) in enumerate(zip(vn_tables, en_tables), 1):
        want = []
        for c in vh:
            w = "" if not c else (lookup(c, columns) or lookup(c, values))
            if w is None:
                errors.append(f"bảng {n}: cột '{c}' chưa có trong bảng 'Tên cột bảng': thêm vào rồi xuất")
            want.append(w if w is not None else "?")
        if eh != want:
            errors.append(f"bảng {n}: tên cột khác bảng thuật ngữ.\n      cần: {want}\n      đang: {eh}")
        if len(vrows) != len(erows):
            errors.append(f"bảng {n}: số dòng lệch (bản gốc {len(vrows)}, bản Anh {len(erows)})")
        for r, (vr, er) in enumerate(zip(vrows, erows), 1):
            if len(vr) != len(er):
                errors.append(f"bảng {n} dòng {r}: số ô lệch ({len(vr)} / {len(er)})")
                continue
            for c, (vc, ec) in enumerate(zip(vr, er)):
                target = values.get(vc)
                if target and ec != target:
                    col = vh[c] if c < len(vh) else c + 1
                    errors.append(f"bảng {n} dòng {r} cột '{col}': phải ghi '{target}' (bản gốc '{vc}', đang '{ec}')")

    vn_c, en_c = COMMENT.sub(" ", vn), COMMENT.sub(" ", en)
    # chữ trong `...` là tên cột hoặc giá trị: dịch theo bảng hay giữ tiếng Việt đều được
    tick_map = {f"`{k}`": f"`{v}`" for k, v in {**columns, **values}.items()}
    vn_ticks = [tick_map.get(t, t) for t in TICK.findall(strip_for_text_keep_ticks(vn_c))]
    en_ticks = [tick_map.get(t, t) for t in TICK.findall(strip_for_text_keep_ticks(en_c))]
    checks = (
        ("mã", ID.findall(QUOTE.sub(" ", strip_for_text(vn_c))) + ID.findall(" ".join(quotes(strip_for_text(vn_c)))),
         ID.findall(QUOTE.sub(" ", strip_for_text(en_c))) + ID.findall(" ".join(quotes(strip_for_text(en_c))))),
        ("nội dung `...`", vn_ticks, en_ticks),
        ("URL", URL.findall(LINK.sub("](…)", vn_c)), URL.findall(LINK.sub("](…)", en_c))),
        ("con số", NUMBER.findall(plain(vn_c)), NUMBER.findall(plain(en_c))),
        ("đích link", link_targets(vn, os.path.dirname(src)), link_targets(en, os.path.dirname(dst))),
        ("thẻ neo", ANCHOR.findall(vn_c), ANCHOR.findall(en_c)),
    )
    for label, a, b in checks:
        missing, extra = Counter(a) - Counter(b), Counter(b) - Counter(a)
        if missing:
            errors.append(f"{label} có ở bản gốc mà bản Anh thiếu: {sorted(missing.elements())[:8]}")
        if extra:
            errors.append(f"{label} bản Anh có thêm (bản gốc không có): {sorted(extra.elements())[:8]}")

    en_quote_text = "\n".join(quotes(en_c))
    for q, n in Counter(quotes(vn_c)).items():
        if en_quote_text.count(q) < n:
            errors.append(f'chữ trong ngoặc kép phải giữ nguyên (chữ trên giao diện): "{q}"')

    a, b = vn.count("[Giả định:"), en.count("[Assumption:")
    if a != b:
        errors.append(f"số nhãn giả định lệch: bản gốc {a} [Giả định: …], bản Anh {b} [Assumption: …]")

    vs, es = sections(vn_c), sections(en_c)
    for vh, body in vs.items():
        eh = expected_heading(vh, g)
        if eh is None:
            continue
        ebody = es.get(eh, "")
        mv = BOLD_START.search(body)
        if mv and values.get(mv.group(1).strip()) and f"**{values[mv.group(1).strip()]}" not in ebody:
            errors.append(f"mục {eh} phải ghi **{values[mv.group(1).strip()]}** (bản gốc: {mv.group(1)})")
        if any(vh.startswith(s) for s in STARTS_WITH_VALUE):
            first = body.strip()
            for k in sorted(values, key=len, reverse=True):
                if first.startswith(k):
                    if not ebody.strip().startswith(values[k]):
                        errors.append(f"mục {eh} phải bắt đầu bằng '{values[k]}' (bản gốc: '{k}')")
                    break

    left = [line.strip() for line in plain(en_c).splitlines() if VIETNAMESE_CHARS.search(line)]
    if left:
        errors.append("còn chữ Việt ngoài ngoặc kép/`...` (chữ giao diện thì đặt trong ngoặc kép):\n      "
                      + "\n      ".join(x[:150] for x in left[:5]))

    for key, value in env_passwords().items():
        if value in en:
            errors.append(f"file chứa giá trị mật khẩu của khóa `{key}` trong .env: xóa ngay (không in giá trị)")

    if re.search(r"^>", en, re.M) and not re.search(r"^>", vn, re.M):
        warnings.append("còn đoạn trích dẫn `>` mà bản gốc không có: nếu là lời hướng dẫn của khuôn thì bỏ")
    return errors, warnings


def strip_for_text_keep_ticks(text):
    return URL.sub(" ", TAG.sub(" ", LINK.sub("](…)", COMMENT.sub(" ", text))))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or "-h" in sys.argv or "--help" in sys.argv:
        print(__doc__)
        return 2
    src = os.path.abspath(args[0])
    dst = os.path.abspath(args[1]) if len(args) > 1 else export_path(src)
    if "--duong-dan" in sys.argv:
        print(f"Bản Anh: {rel(dst)}")
        print("Dòng nguồn (đặt ngay dưới tiêu đề):")
        print(source_line(src))
        return 0
    if not os.path.exists(dst):
        print(f"Chưa có bản Anh: {rel(dst)} (lấy đường dẫn và dòng nguồn bằng --duong-dan)")
        return 1
    errors, warnings = compare(src, dst)
    for w in warnings:
        print(f"  cảnh báo: {w}")
    if errors:
        print(f"{rel(dst)}: {len(errors)} lỗi")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"{rel(dst)}: 0 lỗi, khớp bản gốc {rel(src)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
