#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Kiểm checklist và test case (đầu ra của skill tao-checklist-test-case).

  python -X utf8 kiem-tra-tc.py --test-case <test-case.md> [--nguon <requirement.md> --ma "<regex mã>" --tien-to CART]
      (FILE GỘP, cách mặc định từ 2026-11-18: một bảng 13 cột có cả Kỹ thuật; kiểm phần checklist và phần test case trong cùng file)
  python -X utf8 kiem-tra-tc.py --checklist <checklist.md> [--test-case <test-case.md>] [...]   (cách cũ, hai file)

Thoát mã 1 nếu có LỖI (cảnh báo thì không). Kiểm:
 Checklist : đủ 5 cột đúng tên; mã TC-001 liên tục, không trùng; Ưu tiên, Kỹ thuật thuộc danh sách; Nguồn bắt đầu bằng
             "Có trong tài liệu" hoặc "Suy luận" (không có Giả định); xếp Cao trước; (có --nguon) mọi mã requirement có dòng.
 Test case : đủ 12 cột đúng tên; mã khớp checklist 100%, không trùng, cùng thứ tự; Ưu tiên khớp checklist; Điều kiện trước,
             Dữ liệu test, Kết quả mong đợi không trống; Các bước đánh số 1,2,3 liên tục; không "như TC-xxx" hay nhắc mã TC khác;
             không có mã requirement (R, TL, S..-AC.., M..) trong Kết quả mong đợi; "Bước N" nằm trong số bước; Trạng thái thuộc
             danh sách; Tự động hóa là Chưa có / Có: <đường dẫn> / Không tự động được: <lý do>; ô có CẦN XÁC NHẬN phải có trong mục "Câu hỏi cho BA"; cảnh báo email thật, thiếu "Bước N".
 Dự án viết tài liệu tiếng Anh (testing/<dự-án>/ngon-ngu.json, hướng 2): bảng viết tiếng Anh (ID, Scenario, High, In the documents:,
             Step N…); script đổi nhãn về tiếng Việt rồi kiểm như trên (ngon_ngu.to_vi), và báo lỗi khi ngôn ngữ file lệch ngôn ngữ dự án.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from test_automation import ngon_ngu  # noqa: E402  (hướng 2: test case viết tiếng Anh, đọc qua to_vi)

PRI = ["Cao", "Trung bình", "Thấp"]
TECHNIQUES = ["EP", "BVA", "Bảng quyết định", "Chuyển trạng thái", "Use case", "Đoán lỗi"]
CHECKLIST_HEAD = ["Mã", "Tình huống", "Ưu tiên", "Kỹ thuật", "Nguồn"]
MERGED_HEAD = ["Mã", "Tình huống", "Ưu tiên", "Kỹ thuật", "Điều kiện trước", "Các bước", "Dữ liệu test", "Kết quả mong đợi",
            "Nguồn", "Kết quả thực tế", "Trạng thái", "Người viết", "Tự động hóa"]
TC_HEAD = ["Mã", "Tình huống", "Ưu tiên", "Điều kiện trước", "Các bước", "Dữ liệu test", "Kết quả mong đợi", "Nguồn",
           "Kết quả thực tế", "Trạng thái", "Người viết", "Tự động hóa"]
STATUSES = ["Chưa chạy", "Đạt", "Không đạt", "Bị chặn", "Bỏ qua"]
# Mã requirement dạng thường gặp; dùng để cấm trong "Kết quả mong đợi"
BANNED_CODES = re.compile(r"(?<![\w-])(?:TL-?\d+|R\d{1,3}|M\d{1,3}|S\d\d-AC\d\d|[A-Z]{2,8}-(?:S\d\d-AC\d\d|R\d\d|M\d\d|AC\d\d))(?![\w])")

errors, warnings = [], []
english_words = []  # có file tiếng Anh → thông báo nêu từ tiếng Anh


def english_hint(msg):
    """File tiếng Anh: thông báo nêu đúng tên cột, giá trị, nhãn tiếng Anh cần viết."""
    g = ngon_ngu.glossary()
    terms = {**g.get("Giá trị", {}), **g.get("Tên cột bảng", {}), **dict(ngon_ngu.CELL),
             **{a.rstrip(":"): b.rstrip(":") for a, b in ngon_ngu.CELL}, "Câu hỏi cho BA": "Questions for BA",
             "CẦN XÁC NHẬN": "TO BE CONFIRMED", "Bước": "Step", "Giả định": "Assumption"}
    for vi in sorted(terms, key=len, reverse=True):
        msg = re.sub(rf"(?<![\wÀ-ỹ]){re.escape(vi)}(?![\wÀ-ỹ])", terms[vi], msg)
    return msg


def add_error(msg):
    errors.append(msg)


def add_warning(msg):
    warnings.append(msg)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def read_table(text, where):
    names, rows, order = None, {}, []
    for line in text.splitlines():
        if names is None:
            if line.startswith("| Mã |"):
                names = cells(line)
            continue
        m = re.match(r'^\| (?:<a id="[^"]*"></a>)?(TC-\d+) \|', line)
        if not m:
            continue
        c = cells(line)
        if len(c) != len(names):
            add_error(f"{where} {m.group(1)}: có {len(c)} ô, tiêu đề có {len(names)} cột")
            continue
        if m.group(1) in rows:
            add_error(f"{where}: mã {m.group(1)} xuất hiện hai lần")
        rows[m.group(1)] = dict(zip(names, c))
        order.append(m.group(1))
    if names is None:
        add_error(f"{where}: không thấy bảng có tiêu đề bắt đầu bằng '| Mã |'")
    return names, rows, order


def read_doc(path):
    """Đọc file; file tiếng Anh đổi nhãn về tiếng Việt. Ngôn ngữ file phải khớp ngôn ngữ dự án."""
    raw = Path(path).read_text(encoding="utf-8")
    en_file, en_project = ngon_ngu.is_english(raw), ngon_ngu.path_english(path)
    if en_file != en_project:
        add_error(f"{Path(path).name}: dự án {'viết tài liệu tiếng Anh (ngon-ngu.json)' if en_project else 'viết tiếng Việt'} nhưng file này viết "
          f"{'tiếng Anh' if en_file else 'tiếng Việt'}")
    if en_file:
        english_words.append(path)
    return ngon_ngu.to_vi(raw)


def check_checklist(path, source, code_re, prefix, merged=False):
    t = read_doc(path)
    names, rows, order = read_table(t, "Test case (gộp)" if merged else "Checklist")
    header = MERGED_HEAD if merged else CHECKLIST_HEAD
    if names is not None and names != header:
        add_error(f"{'File gộp' if merged else 'Checklist'}: cột phải đúng thứ tự {header}, hiện là {names}")
    nums = [int(x[3:]) for x in order]
    if nums != list(range(1, len(nums) + 1)):
        add_error("Checklist: mã TC phải liên tục từ TC-001 theo đúng thứ tự dòng")
    for m, r in rows.items():
        if r.get("Ưu tiên") not in PRI:
            add_error(f"Checklist {m}: Ưu tiên '{r.get('Ưu tiên')}' không thuộc {PRI}")
        if r.get("Kỹ thuật") not in TECHNIQUES:
            add_error(f"Checklist {m}: Kỹ thuật '{r.get('Kỹ thuật')}' phải đúng một trong {TECHNIQUES}")
        source_cell = r.get("Nguồn", "")
        if not source_cell.startswith(("Có trong tài liệu", "Suy luận")):
            add_error(f"Checklist {m}: Nguồn phải bắt đầu bằng 'Có trong tài liệu' hoặc 'Suy luận' (Giả định không vào bảng chính)")
        if source_cell.startswith("Suy luận") and len(source_cell) < 40:
            add_warning(f"Checklist {m}: dòng Suy luận nên có một câu lý do đủ rõ")
        if not r.get("Tình huống"):
            add_error(f"Checklist {m}: Tình huống trống")
    # Dòng thêm sau khi requirement đổi lấy số kế tiếp (không đổi mã cũ) nên xếp cuối bảng, không theo thứ tự ưu tiên.
    # Khai báo ở bảng đầu file: "| Dòng thêm sau khi requirement đổi | TC-042, TC-043 (...) |"
    added_later = set()
    mm = re.search(r"\|\s*Dòng thêm sau[^|]*\|([^|]*)\|", t)
    if mm:
        added_later = set(re.findall(r"TC-\d+", mm.group(1)))
    pr = [PRI.index(r["Ưu tiên"]) for k, r in rows.items() if r.get("Ưu tiên") in PRI and k not in added_later]
    if pr != sorted(pr):
        add_error("Checklist: dòng Cao phải xếp trước, rồi Trung bình, rồi Thấp")
    if source and code_re:
        src = Path(source).read_text(encoding="utf-8")
        codes = sorted(set(re.findall(code_re, src)))
        blob = " ".join(r.get("Nguồn", "") for r in rows.values())
        missing = []
        for c in codes:
            short = re.sub(r"^" + re.escape(prefix) + r"-", "", c) if prefix else c
            if not re.search(r"(?<![\w-])" + re.escape(short) + r"(?![\w])", blob):
                missing.append(c)
        # Sunny chốt 2026-12-17: điểm đang chờ BA trả lời được để riêng ở mục "Chưa đưa vào", dòng đó ghi mã requirement
        # và câu hỏi BA đang chờ ("câu A1", "câu B4"… hoặc TL-xx); BA trả lời rồi mới viết test case.
        sec = re.search(r"^##\s*Chưa đưa vào[^\n]*\n(.*?)(?=^##\s|\Z)", t, re.S | re.M)
        waiting = []
        for line in (sec.group(1).splitlines() if sec else []):
            # phải có link tới đúng câu hỏi BA ([câu A1](cau-hoi-cho-ba.md#a1)) và link tới SRS (Sunny chốt 2026-12-17)
            if not (re.search(r"\[câu\s+[ABC]\d{1,2}\]\([^)]*cau-hoi-cho-ba[^)]*#[abc]\d{1,2}\)", line)
                    and re.search(r"\]\([^)]*srs/[^)]*\.md#", line)):
                continue
            for c in missing:
                short = re.sub(r"^" + re.escape(prefix) + r"-", "", c) if prefix else c
                if c not in waiting and re.search(r"(?<![\w-])" + re.escape(short) + r"(?![\w])", line):
                    waiting.append(c)
        missing = [c for c in missing if c not in waiting]
        if waiting:
            print(f"  Chờ BA (mục Chưa đưa vào, có câu hỏi BA): {len(waiting)} mã: {', '.join(waiting)}")
        if missing:
            add_error(f"Checklist: {len(missing)} mã requirement chưa có dòng nào: {', '.join(missing)}"
                      " (điểm chờ BA thì ghi ở mục \"Chưa đưa vào\" kèm link SRS và link câu hỏi BA, ví dụ \"([SRS, S01-AC05](../../../srs/…md#…)) Chờ [câu A1](cau-hoi-cho-ba.md#a1)\")")
        print(f"  Phủ requirement: {len(codes) - len(missing)}/{len(codes)} mã (kể cả mã chờ BA)")
    print(f"  Checklist: {len(rows)} dòng " + ", ".join(f"{p} {sum(1 for r in rows.values() if r.get('Ưu tiên') == p)}" for p in PRI))
    return rows, order


def check_test_case(path, checklist_rows, checklist_order, t=None):
    t = t if t is not None else read_doc(path)
    names, rows, order = read_table(t, "Test case")
    if names is not None:
        missing = [c for c in TC_HEAD if c not in names]
        if missing:
            add_error(f"Test case: thiếu cột {missing}")
    if checklist_rows is not None:
        if set(rows) != set(checklist_rows):
            add_error(f"Test case: mã lệch checklist: chỉ ở checklist {sorted(set(checklist_rows)-set(rows))}, chỉ ở test case {sorted(set(rows)-set(checklist_rows))}")
        if order != checklist_order:
            add_warning("Test case: thứ tự mã khác checklist")
    sec = re.search(r"^## Câu hỏi cho BA\s*$(.*?)(?=^## |\Z)", t, re.S | re.M)
    questions = sec.group(1) if sec else ""
    if not sec:
        add_error('Test case: thiếu mục "## Câu hỏi cho BA" (không có câu hỏi thì ghi "Không có.")')
    for m, r in rows.items():
        for k in ("Điều kiện trước", "Dữ liệu test", "Kết quả mong đợi", "Nguồn", "Tình huống"):
            if not r.get(k, "").strip():
                add_error(f"Test case {m}: cột {k} trống")
        if checklist_rows and m in checklist_rows:
            if r.get("Ưu tiên") != checklist_rows[m].get("Ưu tiên"):
                add_error(f"Test case {m}: Ưu tiên khác checklist")
            if r.get("Tình huống") != checklist_rows[m].get("Tình huống"):
                add_warning(f"Test case {m}: Tình huống không giống nguyên văn checklist")
            if r.get("Nguồn") != checklist_rows[m].get("Nguồn"):
                add_warning(f"Test case {m}: Nguồn không giống checklist")
        steps = [s for s in r.get("Các bước", "").split("<br>") if s.strip()]
        nums = []
        for s in steps:
            mm = re.match(r"^(\d+)\.\s", s)
            nums.append(int(mm.group(1)) if mm else -1)
        if not steps or nums != list(range(1, len(steps) + 1)):
            add_error(f"Test case {m}: Các bước phải đánh số 1, 2, 3… liên tục, mỗi bước một dòng")
        expected = r.get("Kết quả mong đợi", "")
        for k, v in r.items():
            if k in ("Mã", "Tự động hóa", "Kết quả thực tế", "Trạng thái", "Người viết"):
                # tên script đặt theo mã TC; cột ghi khi chạy được nhắc ca khác ("cùng lỗi với TC-001"), quy tắc tự đứng chỉ cho phần thiết kế
                continue
            if re.search(r"\b(như|giống|xem|theo)\s+TC-\d+", v, re.I) or re.search(r"TC-\d+", v):
                add_error(f"Test case {m}: cột {k} nhắc mã TC khác (mỗi case phải tự đứng)")
        if BANNED_CODES.search(expected):
            add_error(f"Test case {m}: Kết quả mong đợi có mã requirement '{BANNED_CODES.search(expected).group(0)}' (mã chỉ ghi ở cột Nguồn)")
        for mm in re.finditer(r"Bước (\d+)(?: đến bước (\d+))?", expected):
            for g in (mm.group(1), mm.group(2)):
                if g and int(g) > len(steps):
                    add_error(f"Test case {m}: kết quả nhắc 'Bước {g}' nhưng chỉ có {len(steps)} bước")
        if len(steps) > 1 and "Bước" not in expected:
            add_warning(f"Test case {m}: kết quả mong đợi nên ghi rõ ở bước nào (có {len(steps)} bước)")
        if r.get("Trạng thái") not in STATUSES:
            add_error(f"Test case {m}: Trạng thái '{r.get('Trạng thái')}' không thuộc {STATUSES}")
        if not r.get("Người viết", "").strip():
            add_warning(f"Test case {m}: Người viết trống")
        au = r.get("Tự động hóa", "").strip()
        if not au.startswith(("Chưa có", "Có:", "Không tự động được:")):
            add_error(f"Test case {m}: Tự động hóa phải bắt đầu bằng Chưa có, Có: <đường dẫn> hoặc Không tự động được: <lý do>")
        elif au.startswith("Có:"):
            file_path = au[3:].strip().strip("`").strip()
            if not file_path or not Path(file_path).exists():
                add_warning(f"Test case {m}: script {file_path} không tồn tại (đường dẫn tính từ gốc repo)")
        elif au.startswith("Không tự động được:") and len(au) < 28:
            add_warning(f"Test case {m}: ghi lý do vì sao không tự động được")
        for em in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", r.get("Dữ liệu test", "") + " " + r.get("Các bước", "")):
            em = em.rstrip(".")
            if not em.lower().endswith("@example.com"):
                add_warning(f"Test case {m}: email '{em}' không phải dữ liệu giả @example.com")
        needs_confirmation = any("CẦN XÁC NHẬN" in v for k, v in r.items() if k not in ("Kết quả thực tế",))
        if needs_confirmation and m not in questions:
            add_error(f"Test case {m}: có CẦN XÁC NHẬN nhưng mục Câu hỏi cho BA không nhắc {m}")
    counts = {}
    for r in rows.values():
        counts[r.get("Trạng thái", "?")] = counts.get(r.get("Trạng thái", "?"), 0) + 1
    print(f"  Test case: {len(rows)} case; trạng thái: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checklist", help="bỏ trống = file gộp (chỉ cần --test-case)")
    ap.add_argument("--test-case")
    ap.add_argument("--nguon")
    ap.add_argument("--ma", help="biểu thức chính quy của mã requirement trong file nguồn, ví dụ CART-(?:S\\d\\d-AC\\d\\d|R\\d\\d|M\\d\\d)")
    ap.add_argument("--tien-to", default="", help="tiền tố mã bỏ đi trong cột Nguồn, ví dụ CART")
    a = ap.parse_args()
    print("Kiểm checklist/test case")
    if not a.checklist:
        if not a.test_case:
            sys.exit("Cần --test-case (file gộp) hoặc --checklist")
        _, merged_order = check_checklist(a.test_case, a.nguon, a.ma, a.tien_to, merged=True)
        check_test_case(a.test_case, None, merged_order, ngon_ngu.to_vi(Path(a.test_case).read_text(encoding="utf-8")))
    else:
        checklist_rows, checklist_order = check_checklist(a.checklist, a.nguon, a.ma, a.tien_to)
        if a.test_case:
            check_test_case(a.test_case, checklist_rows, checklist_order)
    show = english_hint if english_words else (lambda x: x)
    for w in warnings:
        print("  CẢNH BÁO:", show(w))
    for e in errors:
        print("  LỖI:", show(e))
    print(f"Kết quả: {len(errors)} lỗi, {len(warnings)} cảnh báo")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
