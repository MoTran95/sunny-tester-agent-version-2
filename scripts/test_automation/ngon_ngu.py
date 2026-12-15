"""Ngôn ngữ tài liệu của dự án (hướng 2, người dùng chốt 2026-12-10): tài liệu có thể viết thẳng bằng tiếng Anh.

- `project_lang(slug)`: "en" nếu `testing/<slug>/ngon-ngu.json` ghi {"tai_lieu": "en"}, mặc định "vi".
- `is_english(text)`: file này viết tiếng Anh không (nhìn tên mục `## ...` và tên cột bảng).
- `to_vi(text)`: đổi NHÃN CẤU TRÚC của tài liệu tiếng Anh về nhãn tiếng Việt (tên mục, tên cột, giá trị đứng riêng,
  chữ đậm đầu mục, [Assumption: …], **Run N: …**, các dòng "Build:"…) để script đọc như bản tiếng Việt.
  Trong ô bảng test case còn đổi đầu ô (In the documents:, See also:, Yes:…), "Step N" → "Bước N", TO BE CONFIRMED.
  Nội dung câu chữ giữ nguyên. Bản tiếng Việt đi qua không đổi. Chỉ dùng để ĐỌC, không ghi kết quả này ra file.
- `tc_header(line)`, `value_vi(s)`: đọc bảng test case tiếng Anh mà giữ nguyên nội dung ô (truy vết băm nội dung ô).
- `path_english(path)`: file thuộc dự án viết tiếng Anh không.
- `label(vi, english)`: nhãn để GHI vào file (trả bản Anh khi english=True).
Bảng thuật ngữ: memories/conventions/xuat-ban-tieng-anh.md (một nguồn cho cả xuất bản tiếng Anh và tài liệu tiếng Anh).
"""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY = ROOT / "memories" / "conventions" / "xuat-ban-tieng-anh.md"

# Nhãn trong thân bug/kế hoạch mà script đọc hoặc ghi (không nằm trong bảng thuật ngữ vì không đứng riêng).
INLINE = [
    ("[Giả định:", "[Assumption:"),
    ("Số build:", "Build:"),
    ("Hệ thống:", "System:"),
    ("Trình duyệt:", "Browser:"),
    ("Tài khoản:", "Account:"),
    ("Mã Jira:", "Jira key:"),
    ("Kết quả chạy:", "Run result:"),
    ("Ảnh màn hình:", "Screenshots:"),
    ("Điều kiện đóng bug:", "Condition to close the bug:"),
    ("Biến thể và ý phụ (không tính vào điều kiện đóng):", "Variants and side checks (not counted in the closing condition):"),
    ("ý đạt", "checks passed"),
    ("(Đề xuất; team hoặc PO sẽ chốt.)", "(Suggestion; the team or PO decides.)"),
]
CELL = [  # đầu ô (hoặc đầu dòng sau <br>) trong bảng test case: cột Nguồn, cột Tự động hóa
    ("Có trong tài liệu:", "In the documents:"),
    ("Suy luận:", "Inferred:"),
    ("Tra thêm:", "See also:"),
    ("Không tự động được:", "Cannot be automated:"),
    ("Có:", "Yes:"),
]
RUN = [  # dòng đầu mỗi lần re-test: **Lần N: <ngày> lúc <giờ>: KẾT LUẬN.**
    ("KHÔNG ĐẠT, đề nghị Mở lại", "FAILED, suggest Reopen"),
    ("ĐẠT, đề nghị Đóng", "PASSED, suggest Close"),
    ("KHÔNG KẾT LUẬN", "INCONCLUSIVE"),
    (" lúc ", " at "),
]


def _rows(lines):
    out = {}
    for line in lines:
        if line.startswith("|") and not re.match(r"^\|[-| :]+\|\s*$", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[0] != "Bản gốc":
                out[cells[0]] = cells[1]
    return out


@lru_cache(maxsize=1)
def glossary():
    """{'Tên mục': {vi: en}, 'Tên cột bảng': {...}, 'Giá trị': {...}, ...}"""
    out, name, buf = {}, None, []
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines() + ["### _"]:
        if line.startswith("### "):
            if name:
                out[name] = _rows(buf)
            name, buf = line[4:].split("(")[0].strip(), []
        else:
            buf.append(line)
    return out


def _reverse(table):
    rev = {}
    for vi, en in table.items():
        rev.setdefault(en, vi)  # "Major" ← "Lớn" (mục đầu tiên thắng, "Nặng" là tên cũ)
    return rev


@lru_cache(maxsize=1)
def _maps():
    g = glossary()
    return _reverse(g.get("Tên mục", {})), _reverse(g.get("Tên cột bảng", {})), _reverse(g.get("Giá trị", {}))


def project_lang(slug):
    f = ROOT / "testing" / str(slug) / "ngon-ngu.json"
    if f.exists():
        try:
            return (json.loads(f.read_text(encoding="utf-8")).get("tai_lieu") or "vi").lower()
        except ValueError:
            return "vi"
    return "vi"


def is_english(text):
    heads, cols, _ = _maps()
    for line in text.splitlines():
        if line.startswith("| ID | Scenario |"):  # bảng test case tiếng Anh
            return True
        if line.startswith("## "):
            h = re.sub(r"^\d+\.\s+", "", line[3:].strip())
            if h in heads and h not in glossary().get("Tên mục", {}):
                return True
    return False


def heading_vi(h):
    """Tên mục (không có '## ') đổi về tiếng Việt nếu là tên mục tiếng Anh trong bảng thuật ngữ."""
    m = re.match(r"^(\d+\.\s+)?(.*)$", h.strip())
    return (m.group(1) or "") + _maps()[0].get(m.group(2), m.group(2))


def project_of(path):
    """Slug dự án từ đường dẫn .../testing/<slug>/...; không có thì None."""
    parts = Path(path).resolve().parts
    for i, x in enumerate(parts[:-1]):
        if x == "testing" and i + 1 < len(parts) - 1:
            return parts[i + 1]
    return None


def path_english(path):
    """File này thuộc dự án viết tài liệu tiếng Anh không (ngon-ngu.json)."""
    slug = project_of(path)
    return bool(slug) and project_lang(slug) == "en"


def tc_header(line):
    """Dòng tiêu đề bảng test case ('| Mã | …' hoặc '| ID | …') → tên cột tiếng Việt; dòng khác → None.
    Script đọc test case dùng hàm này để nhận cả bảng tiếng Anh mà vẫn giữ nguyên nội dung ô."""
    if not line.startswith(("| Mã |", "| ID |")):
        return None
    cols = _maps()[1]
    return [cols.get(c.strip(), c.strip()) for c in line.strip().strip("|").split("|")]


def value_vi(s):
    """Giá trị đứng riêng (High, Passed, Not run…) → bản tiếng Việt; chữ khác giữ nguyên."""
    s = (s or "").strip()
    return _maps()[2].get(s, s)


def _cell_vi(s):
    for a, b in CELL:
        if s.startswith(b):
            s = a + s[len(b):]
        s = s.replace("<br>" + b, "<br>" + a)
    s = re.sub(r"\bSteps (\d+) to (\d+)", r"Bước \1 đến bước \2", s)
    s = re.sub(r"\bStep (\d+)", r"Bước \1", s)
    return s.replace("TO BE CONFIRMED", "CẦN XÁC NHẬN")


cell_vi = _cell_vi


def label(vi, english):
    """Nhãn để ghi ra file: tìm trong bảng thuật ngữ và INLINE; không có thì giữ nguyên."""
    if not english:
        return vi
    for table in glossary().values():
        if vi in table:
            return table[vi]
    for a, b in INLINE + RUN:
        if a == vi:
            return b
    return vi


def to_vi(text, extra=None):
    """extra: {vi: en} riêng của dự án (khóa \"tieng_anh\" trong thang-muc-do-bug.json)."""
    if not is_english(text):
        return text
    heads, cols, values = _maps()
    if extra:
        values = {**values, **_reverse(extra)}
    out, section, table_head_next = [], None, False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("## "):
            m = re.match(r"^(\d+\.\s+)?(.*)$", line[3:].strip())
            section = heads.get(m.group(2), m.group(2))
            out.append("## " + (m.group(1) or "") + section)
            continue
        if line.startswith("|"):
            is_head = i + 1 < len(lines) and re.match(r"^\|[-| :]+\|\s*$", lines[i + 1] or "")
            if not re.match(r"^\|[-| :]+\|\s*$", line):
                cells = line.strip()[1:-1].split("|") if line.strip().endswith("|") else None
                if cells is not None:
                    new = []
                    for c in cells:
                        s = c.strip()
                        t = (cols.get(s) or values.get(s)) if is_head else (values.get(s) or _cell_vi(s))
                        new.append(c.replace(s, t, 1) if t and s and t != s else c)
                    line = "|" + "|".join(new) + "|"
            out.append(line)
            continue
        m = re.match(r"^(\s*\*\*)([^*]+?)(\.?\*\*)(.*)$", line)
        if m and m.group(2).strip() in values:
            line = m.group(1) + values[m.group(2).strip()] + m.group(3) + m.group(4)
        m = re.match(r"^(\*\*)Run (\d+): (.*)$", line)
        if m:
            rest = m.group(3)
            for a, b in RUN:
                rest = rest.replace(b, a)
            line = f"**Lần {m.group(2)}: {rest}"
        if section == "Tần suất":
            for en_word in sorted(values, key=len, reverse=True):
                if line.startswith(en_word):
                    line = values[en_word] + line[len(en_word):]
                    break
        for a, b in INLINE:
            line = line.replace(b, a)
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")
