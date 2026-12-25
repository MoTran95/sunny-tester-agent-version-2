#!/usr/bin/env python3
"""Check an extra-tests file (output of the skill suggest-extra-tests). Read-only.

Run from the repo root (Windows: python, Mac: python3):
    python -X utf8 .claude/skills/suggest-extra-tests/scripts/validate-extra-tests.py testing/<project>/extra-tests-<feature>.md

Why: extra tests are optional ideas, so it is easy for the AI to invent them. Every row must name one entry of
references/source-catalog.md (of the same type) AND link to a requirement that really exists; an answer or a number the
requirement does not give must be a question, not a guess. There is no limit on the number of rows (Sunny 2026-12-25): the real
risk of the project decides, so every row must state its own risk and a repeated risk or idea is an error (padding).

--skip-links: do not resolve links (only for the neutral template, whose SRS does not exist).
Exit code: 0 = no error, 1 = errors found.
"""
import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CATALOG = Path(__file__).resolve().parents[1] / "references" / "source-catalog.md"
HEADER = ["Mã", "Loại", "Ca gợi ý", "Rủi ro", "Ưu tiên", "Cách thử", "Kết quả mong đợi", "Căn cứ", "Trước khi thử"]
TYPES = ["Ad-hoc", "Security", "Performance"]
PRIORITIES = ["Cao", "Trung bình", "Thấp"]
UNCONFIRMED = "CẦN XÁC NHẬN"
QUESTIONS, COVERED, SKIPPED = "Câu hỏi cần trả lời trước khi thử", "Đã có trong test case chức năng", "Không gợi ý"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# a number the team has to own: 3 giây, 200 ms, 1.000 người, 95%
MEASURE = re.compile(r"\d[\d.,]*\s*(?:giây|ms|mili giây|phút|%|người|yêu cầu|lượt|request)", re.I)
MEASURE_SOURCE = re.compile(r"tham khảo|theo requirement|team đưa|theo SLA|bản trước", re.I)


def split_row(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def load_catalog(path=CATALOG):
    """{type: [label, …]} read from the first column of each table in source-catalog.md."""
    labels, current = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
        m = re.match(r"\| `([^`]+)` \|", line)
        if m and current in TYPES:
            labels.setdefault(current, []).append(m.group(1))
    return labels


def section(text, title):
    m = re.search(rf"^## {re.escape(title)}[ \t]*\r?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return None if m is None else m.group(1)


def has_label(cell, label):
    return re.search(re.escape(label) + r"(?![\w.])", cell) is not None


def broken_link(base, target):
    """Reason a relative .md link is broken, or None."""
    path, _, anchor = target.partition("#")
    f = (base / path).resolve()
    if not f.is_file():
        return f"không có tệp {path}"
    if anchor and f'id="{anchor}"' not in f.read_text(encoding="utf-8"):
        return f"tệp có thật nhưng không có dòng `{anchor}`"
    return None


def no_lockout(folder):
    """True when the tester confirmed that wrong passwords never lock an account (auto-config.json, login.lockout = false)."""
    try:
        return json.loads((folder / "auto-config.json").read_text(encoding="utf-8")).get("login", {}).get("lockout") is False
    except (OSError, ValueError, AttributeError):
        return False


def check_row(cells, catalog, base, skip_links):
    out = []
    code, kind, idea, risk, priority, steps, expected, basis, before = cells
    if kind not in TYPES:
        return [f"Loại '{kind}' phải là một trong {TYPES}"]
    if priority not in PRIORITIES:
        out.append(f"Ưu tiên '{priority}' phải là một trong {PRIORITIES}")
    for name, value in (("Ca gợi ý", idea), ("Rủi ro", risk), ("Cách thử", steps), ("Kết quả mong đợi", expected), ("Trước khi thử", before)):
        if not value:
            out.append(f"cột {name} đang trống")
    if steps and not steps.startswith("1. "):
        out.append("cột Cách thử phải đánh số từng bước, bắt đầu bằng '1. '")

    used = [x for x in catalog[kind] if has_label(basis, x)]
    if not used:
        other = [x for k in TYPES if k != kind for x in catalog[k] if has_label(basis, x)]
        out.append(f"Căn cứ ghi nguồn của loại khác ({', '.join(other)})" if other
                   else "Căn cứ chưa ghi nguồn nào có trong references/source-catalog.md")
    targets = [t for t in LINK.findall(basis) if "srs/" in t and "#" in t]
    if not targets:
        out.append("Căn cứ chưa có link tới dòng requirement trong SRS")
    if not skip_links:
        for t in targets:
            why = broken_link(base, t)
            if why:
                out.append(f"link requirement hỏng: {why}")

    if kind != "Ad-hoc" and "cho phép" not in before:
        out.append("ca Security, Performance phải ghi 'Team cho phép' ở cột Trước khi thử")
    if any("CT-PT" in x for x in used) and "công cụ" not in before:
        out.append("ca tạo tải phải ghi cần công cụ và người có kinh nghiệm ở cột Trước khi thử")
    text = idea + " " + steps
    wrong_otp = re.search(r"sai OTP|OTP sai", text, re.I)
    wrong_input = wrong_otp or re.search(r"nhập sai|sai mật khẩu|mật khẩu sai", text, re.I)
    if wrong_input and (wrong_otp or not no_lockout(base)):
        if not re.search(r"có thể khóa tài khoản.*hỏi trước số lần", before, re.I):
            out.append("ca có nhập sai phải ghi 'có thể khóa tài khoản, hỏi trước số lần được thử' ở cột Trước khi thử")
        if re.search(r"không (?:bị )?khóa tài khoản", before, re.I):
            out.append("dự án chưa chốt login.lockout = false trong auto-config.json: không được ghi 'không khóa tài khoản'; hỏi người test")
        if re.search(r"\b(?:[2-9]|\d{2,}|hai|ba|bốn|năm|mười)\s+lần", steps, re.I) and not re.search(r"team đã cho \d+ lần", before, re.I):
            out.append("ca có nhập sai: mỗi kiểu sai chỉ thử một lần. Team đã cho con số thì ghi 'team đã cho N lần' ở cột Trước khi thử")
    if kind == "Performance" and MEASURE.search(expected) and not MEASURE_SOURCE.search(expected):
        out.append("Kết quả mong đợi có con số nhưng không nói số lấy từ đâu (theo requirement, team đưa, bản trước, hoặc tham khảo)")
    return out


def validate(path, skip_links=False, catalog_path=CATALOG):
    """(errors, {type: count}, number of rows waiting for an answer)"""
    text = path.read_text(encoding="utf-8")
    catalog = load_catalog(catalog_path)
    missing = [t for t in TYPES if not catalog.get(t)]
    if missing:
        return [f"danh mục nguồn không đọc được phần {', '.join(missing)}"], {}, 0
    errors, counts, seen, waiting = [], {}, [], set()
    said, last_priority = {}, {}
    lines = text.splitlines()
    head = next((i for i, x in enumerate(lines) if x.startswith("| Mã |")), None)
    if head is None:
        return ["không thấy bảng ca gợi ý (dòng tiêu đề bắt đầu bằng '| Mã |')"], {}, 0
    if split_row(lines[head]) != HEADER:
        errors.append(f"bảng phải đúng {len(HEADER)} cột theo thứ tự {HEADER}")
    else:
        for line in lines[head + 2:]:
            if not line.startswith("|"):
                break
            cells = split_row(line)
            code = cells[0] if cells else "?"
            if len(cells) != len(HEADER):
                errors.append(f"{code}: có {len(cells)} ô, phải đủ {len(HEADER)}")
                continue
            if not re.fullmatch(r"EX-\d{2,}", code):
                errors.append(f"mã '{code}' phải có dạng EX-01")
            if code in seen:
                errors.append(f"{code}: mã bị trùng")
            seen.append(code)
            counts[cells[1]] = counts.get(cells[1], 0) + 1
            if UNCONFIRMED in line:
                waiting.add(code)
            for col in (2, 3):   # same idea or same risk twice = padding
                key = (col, re.sub(r"\W+", " ", cells[col]).strip().lower())
                if key[1] and key in said:
                    errors.append(f"{code}: cột {HEADER[col]} giống hệt {said[key]}: gộp lại hoặc bỏ một ca")
                said.setdefault(key, code)
            if cells[4] in PRIORITIES:
                rank = PRIORITIES.index(cells[4])
                if rank < last_priority.get(cells[1], 0):
                    errors.append(f"{code}: ca ưu tiên cao hơn phải xếp trên trong cùng loại {cells[1]}")
                last_priority[cells[1]] = max(rank, last_priority.get(cells[1], 0))
            errors += [f"{code}: {e}" for e in check_row(cells, catalog, path.parent, skip_links)]
        if not seen:
            errors.append("bảng chưa có ca nào")

    for title in (QUESTIONS, COVERED, SKIPPED):
        if section(text, title) is None:
            errors.append(f"thiếu mục '## {title}'")
    asked = set(re.findall(r"EX-\d{2,}", " ".join(re.findall(r"\*\*([^*]+)\*\*", section(text, QUESTIONS) or ""))))
    for code in sorted(waiting - asked):
        errors.append(f"{code}: có {UNCONFIRMED} nhưng chưa có câu hỏi ở mục '{QUESTIONS}'")
    for code in sorted(asked - set(seen)):
        errors.append(f"câu hỏi nhắc {code} nhưng bảng không có ca này")
    if "chưa ca nào được chạy" not in text:
        errors.append("đầu file phải ghi rõ 'chưa ca nào được chạy' (skill này chỉ gợi ý)")
    if not skip_links:
        for t in LINK.findall(section(text, COVERED) or ""):
            why = None if t.startswith("http") else broken_link(path.parent, t)
            if why:
                errors.append(f"mục '{COVERED}': link hỏng: {why}")
    return errors, counts, len(waiting)


def main():
    ap = argparse.ArgumentParser(description="Check an extra-tests file")
    ap.add_argument("file")
    ap.add_argument("--skip-links", action="store_true")
    a = ap.parse_args()
    path = Path(a.file)
    if not path.is_file():
        print(f"Không thấy tệp {a.file}")
        return 1
    errors, counts, waiting = validate(path, a.skip_links)
    print(f"Kiểm gợi ý test thêm: {', '.join(f'{k} {v}' for k, v in counts.items()) or 'không có ca'}; chờ trả lời: {waiting}")
    for e in errors:
        print(f"  LỖI: {e}")
    print(f"Kết quả: {len(errors)} lỗi")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
