#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Truy vết bộ smoke test (testing/<dự-án>/smoke-test.md) về test case gốc và requirement.

Dùng:
  python -X utf8 scripts/truy-vet-smoke.py kiem <dự-án>
      CHỈ ĐỌC, không ghi file, in gọn vài dòng. So test case gốc và requirement hiện tại với mốc smoke
      đã chốt: báo smoke case nào "Cần xem lại" (requirement mà test case gốc dựa vào đã đổi),
      "Test case đã sửa", "Test case không còn". Thoát mã 1 nếu có việc cần làm.
      Thời gian vượt mục tiêu chỉ là lưu ý, không phải lỗi (mục đích smoke quan trọng hơn thời gian).
      Cũng chỉ LƯU Ý (không phải lỗi): test case gốc có ⚠️ (đang lệch hệ thống), "cố ý nhập sai N lần", tác dụng phụ khó
      đảo ngược, không có mã requirement; requirement nháp; case chưa chạy thật; dòng 'Case mới'/'Ngoài repo' (không truy vết được).
  python -X utf8 scripts/truy-vet-smoke.py chot <dự-án> -m "đã làm gì" [--nguoi "Tên"]  (mặc định: .nguoi-test)
      Chốt mốc mới: "bộ smoke hiện tại đã khớp test case và requirement hiện tại". Thêm một dòng vào
      "Lịch sử tạo và cập nhật" và làm mới mục "Truy vết". Chốt sau khi đã chốt truy vết từng tính năng.

  python -X utf8 scripts/truy-vet-smoke.py ghi-luot <dự-án> --build "<số bản ở chân trang>" --ket-qua "1=Đạt,2=Không đạt,..." [--ghi-chu "..."]
      Ghi MỘT lượt chạy smoke (một build) vào mục "Lượt chạy" của smoke-test.md. Số trong --ket-qua là cột # của bảng;
      trạng thái ∈ Đạt, Đạt kèm lỗi đã biết, Không đạt, Bị chặn, Bỏ qua, Chưa chạy; case không nêu = Chưa chạy.
      Script tự tính quyết định (Nhận/Trả build) theo tiêu chí "Không đạt thì dừng". Chỉ ghi khối Lượt chạy.

Ví dụ: python -X utf8 scripts/truy-vet-smoke.py kiem <dự-án>

CHỈ MỘT FILE smoke. Nguồn sự thật là cột "Mã case gốc" của bảng 7 cột: mỗi ô có link dạng
[Tên module · TC-005](dang-nhap/test-case.md#tc-005); script đọc link để biết tính năng và test case.
Mốc nằm ngay trong smoke-test.md (một dòng chú thích HTML "SMOKE-MOC", người đọc không thấy), lịch sử
là bảng trong chính file; không có file trạng thái riêng. Mỗi tính năng cần có truy-vet-cau-hinh.json.
Cách tính "đổi" dùng lại hàm của scripts/truy-vet.py nên đồng nhất với truy vết của từng tính năng.
"""
import argparse
import datetime
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
def _default_author():
    """Tên người test của máy này: `.nguoi-test` (xem scripts/test_automation/config.py)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from test_automation.config import default_author
    return default_author()

spec = importlib.util.spec_from_file_location("truy_vet", ROOT / "scripts" / "truy-vet.py")
tv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tv)

TV_START = "<!-- TRUY-VET:BAT-DAU (tự sinh bởi scripts/truy-vet-smoke.py, không sửa tay) -->"
TV_END = "<!-- TRUY-VET:KET-THUC -->"
LS_START = "<!-- LICH-SU:BAT-DAU (tự sinh bởi scripts/truy-vet-smoke.py, không sửa tay) -->"
LS_END = "<!-- LICH-SU:KET-THUC -->"
LC_START = "<!-- LUOT-CHAY:BAT-DAU (tự sinh bởi scripts/truy-vet-smoke.py ghi-luot, không sửa tay) -->"
LC_END = "<!-- LUOT-CHAY:KET-THUC -->"
RUN_STATUSES = ("Đạt", "Đạt kèm lỗi đã biết", "Đạt kèm ý phụ sai", "Không đạt", "Không kết luận", "Bị chặn", "Bỏ qua", "Chưa chạy")
BASELINE = re.compile(r"<!-- SMOKE-MOC: (\{.*?\}) -->")
# Chữ "email" đứng một mình (ô email, nhập email) KHÔNG phải tác dụng phụ: trước 2026-12-18 mọi ca đăng nhập bị gắn nhầm.
# Chỉ tính khi thật sự gửi/nhận/mở thư, hộp thư, OTP, SMS.
SIDE_EFFECT = re.compile(r"(?:[Bb]ấm|[Nn]hấn|[Cc]họn)[^.<]{0,40}(?:Gửi|Phê duyệt|Từ chối|Trả lại|Xóa|Xoá|Hủy|Thanh toán|Chuyển tiền)"
                         r"|\bSMS\b|\bOTP\b|hộp thư|(?:[Gg]ửi|[Nn]hận(?: được)?|[Mm]ở)\s+(?:thư|tin|e-?mail|mail)\b"
                         r"|e-?mail\s+(?:chứa|có)\s+(?:OTP|mã|link|liên kết)|\b[Ii]nbox\b"
                         r"|\b(?:[Ss]end|[Ss]ends|[Ss]ent|[Rr]eceive|[Rr]eceives|[Oo]pen)\s+(?:an?\s+|the\s+)?e-?mail\b")
# "cố ý nhập sai N lần", cho phép tới 2 chữ chen giữa ("cố ý nhập sai đúng 3 lần"): trước 2026-12-18 bỏ sót TC-015.
LOCKOUT = re.compile(r"cố ý nhập sai(?:\s+[^\s\d|<]+){0,2}\s+(\d+)\s+lần")
LINK = re.compile(r"\[([^\]]+)\]\(([^)#]+)#(tc-\d+)\)")
HISTORY_ROW = re.compile(r"^\| \d{4}-\d\d-\d\d ", re.M)
SECTION_KINDS = ("Cố định", "Theo build")


def anchors(path):
    return set(re.findall(r'<a id="([^"]+)"></a>', tv.read(path)))


def load_feature(rel_dir, project_dir, cache):
    """Đọc requirement + test case của một tính năng (đồng nhất cách tính với truy-vet.py)."""
    if rel_dir in cache:
        return cache[rel_dir]
    cfg_p = project_dir / rel_dir / "truy-vet-cau-hinh.json"
    if not cfg_p.exists():
        sys.exit(f"Chưa có {cfg_p}: tính năng này chưa làm truy vết")
    cfg = json.loads(tv.read(cfg_p))
    srs_t, analysis_text = tv.read(ROOT / cfg["srs"]), tv.read(ROOT / cfg["bang_soat"])
    tc_t = tv.read(ROOT / cfg["test_case"])
    checklist_text = tc_t if not cfg.get("checklist") else tv.read(ROOT / cfg["checklist"])
    cur = tv.parse_srs(srs_t, cfg["tien_to"])
    ba = tv.parse_ba(analysis_text, cfg["tien_to"])
    for k, v in cur.items():
        v["ba_hash"] = tv.h([x for e in ba.get(k, {}).get("ba", []) for x in (e["text"], e["stt"])])
    cur.update(tv.parse_tl(analysis_text))
    for k, v in cur.items():
        v["ten"] = cfg["ten_ngan"].get(k) or tv.cut(v["nghia"] or v["nguyen_van"], 40)
    f = dict(nhap=bool(re.search(r"chưa BA xác nhận|\(nháp", tc_t[:3000])), cfg=cfg, cur=cur, ck=tv.parse_tc(checklist_text), tcs=tv.parse_tc(tc_t), bs=ROOT / cfg["bang_soat"], srs=ROOT / cfg["srs"],
             srs_ids=anchors(ROOT / cfg["srs"]), bs_ids=anchors(ROOT / cfg["bang_soat"]), tc_ids=anchors(ROOT / cfg["test_case"]))
    cache[rel_dir] = f
    return f


def row_hash(f, t):
    return tv.h([f["ck"].get(t, {}).get("row", ""), f["tcs"].get(t, {}).get("row", "")])


def parse_smoke(text, project_dir):
    """Đọc bảng 7 cột (tiêu đề bắt đầu '| # | Smoke case |') -> (danh sách dòng, vấn đề, tổng phút)."""
    rows, names, problems, total, outside, all_cases = [], None, [], 0.0, [], []
    for line in text.splitlines():
        if names is None:
            if line.startswith("| # | Smoke case |"):
                names = tv.cells(line)
            continue
        if not re.match(r"^\| \d+ \|", line):
            if rows and not line.startswith("|"):
                break
            continue
        c = tv.cells(line)
        if len(c) != len(names):
            problems.append(f"Dòng {c[0]}: có {len(c)} ô, tiêu đề có {len(names)} cột")
            continue
        d = dict(zip(names, c))
        all_cases.append(d["#"])
        tm = re.search(r"(\d+(?:[,.]\d+)?)\s*phút", d["Thời gian ước tính"])
        if tm:
            total += float(tm.group(1).replace(",", "."))
        else:
            problems.append(f"Dòng {d['#']}: cột Thời gian ước tính chưa có số phút")
        if d["Phần"] not in SECTION_KINDS:
            problems.append(f"Dòng {d['#']}: cột Phần chỉ được ghi {SECTION_KINDS}, hiện là '{d['Phần']}'")
        m = LINK.search(d["Mã case gốc"])
        if not m:
            cell = d["Mã case gốc"]
            if cell.startswith(("Case mới", "Ngoài repo")):
                outside.append(f"Dòng {d['#']} ({cell.split('·')[0].strip()}): chưa có test case gốc trong repo nên không truy vết được; kiểm tay khi requirement đổi")
            else:
                problems.append(f"Dòng {d['#']}: cột Mã case gốc chưa có link dạng [Tên · TC-005](thư-mục/test-case.md#tc-005); case mới ghi 'Case mới', case ngoài repo ghi 'Ngoài repo: <nguồn> · <mã>'")
            continue
        tc_dir = (project_dir / m.group(2)).resolve().parent.relative_to(project_dir).as_posix()
        rows.append(dict(n=d["#"], rel_dir=tc_dir, tc=m.group(3).upper(), nhan=m.group(1), key=f"{tc_dir}/{m.group(3).upper()}"))
    if names is None:
        sys.exit("Không thấy bảng 7 cột (tiêu đề '| # | Smoke case |')")
    return rows, problems, total, outside, all_cases


def link_code(f, c, project_dir, with_name=True):
    """Mã requirement thành link: ưu tiên thẻ neo theo mã; chưa có neo thì link tới đúng dòng (#L<số dòng>, trang HTML có neo này)."""
    v = f["cur"].get(c)
    t = f" {v['ten']}" if v and with_name else ""
    if not v:
        return f"{c}{t}"
    low = f"{f['cfg']['tien_to'].lower()}-{c.lower()}"
    if c.startswith("TL-"):
        return f"[{c}]({tv.rel(project_dir, f['bs'])}#{c.lower() if c.lower() in f['bs_ids'] else 'L' + str(v['dong'])}){t}"
    return f"[{c}]({tv.rel(project_dir, f['srs'])}#{low if low in f['srs_ids'] else 'L' + str(v['dong'])}){t}"


def write_smoke_file(sm_p, text, rows, info, cache, project_dir, new_baseline, new_row):
    """Chỉ chạy khi chốt: làm mới mục Truy vết, mốc (một dòng chú thích), thêm dòng lịch sử, dòng Cập nhật lần cuối."""
    T = ["| # | Test case gốc | Requirement mà test case dựa vào |", "|---|---|---|"]
    for r in rows:
        f = cache[r["rel_dir"]]
        codes = "<br>".join(link_code(f, c, project_dir) for c in info[r["key"]]["ma"]) or "—"
        T.append(f"| {r['n']} | [{r['nhan']}]({r['rel_dir']}/test-case.md#{r['tc'].lower()}) | {codes} |")
    new = re.sub(re.escape(TV_START) + r".*?" + re.escape(TV_END), lambda m: "\n".join([TV_START] + T + [TV_END]), text, flags=re.S)
    old_section = new.split(LS_START)[1].split(LS_END)[0]
    old_rows = [l for l in old_section.splitlines() if HISTORY_ROW.match(l)]
    H = ["| Thời điểm | Việc | Người | Nội dung | Số case · tổng phút (ước lượng) | Commit |", "|---|---|---|---|---|---|", new_row] + old_rows
    new = re.sub(re.escape(LS_START) + r".*?" + re.escape(LS_END), lambda m: "\n".join([LS_START] + H + [LS_END]), new, flags=re.S)
    baseline = "<!-- SMOKE-MOC: " + json.dumps(dict(case=new_baseline), ensure_ascii=False, separators=(",", ":")) + " -->"
    new = BASELINE.sub(lambda m: baseline, new) if BASELINE.search(new) else new.replace(LS_END, LS_END + "\n" + baseline, 1)
    c = new_row.strip().strip("|").split("|")
    updated_line = f"| Cập nhật lần cuối | {c[0].strip()} ({c[1].strip().lower()}: {c[3].strip()}) |"
    if re.search(r"^\| Cập nhật lần cuối \|.*$", new, flags=re.M):
        new = re.sub(r"^\| Cập nhật lần cuối \|.*$", lambda m: updated_line, new, flags=re.M)
    else:
        new = re.sub(r"^(\| Ngày lập \|.*)$", lambda m: m.group(1) + "\n" + updated_line, new, count=1, flags=re.M)
    sm_p.write_text(new, encoding="utf-8")



def _kst():
    import importlib.util
    spec = importlib.util.spec_from_file_location("kst", ROOT / "scripts" / "kiem-su-that.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def doi_chieu_may(a, ghi, may, ten_bo):
    """ghi: {khoá: trạng thái AI đưa}; may: {khoá: trạng thái máy ghi cùng build}. Lệch → dừng. Không có máy ghi → bắt buộc --theo-loi."""
    co_ket_luan = ("Đạt", "Đạt kèm lỗi đã biết", "Đạt kèm ý phụ sai", "Không đạt", "Không kết luận")
    if may:
        lech = [f"{k}: ghi `{ghi[k]}`, máy ghi `{may[k]}`" for k in ghi if k in may and may[k] in co_ket_luan and ghi[k] != may[k]
                and not (ghi[k] == "Đạt kèm lỗi đã biết" and may[k] == "Không đạt")]
        if lech:
            sys.exit(f"--ket-qua khác kết quả máy ghi khi chạy build {a.build} ({ten_bo}): " + "; ".join(lech)
                     + ". Chép đúng kết quả máy ghi; không ghi gì.")
        return
    if not a.theo_loi.strip():
        sys.exit(f"Build {a.build} chưa có lượt chạy tự động nào máy ghi ({ten_bo}). Lượt chạy tay: thêm --theo-loi "
                 "\"<lời người test báo kết quả, nguyên văn>\" để ghi rõ kết quả đến từ người test. Không ghi gì.")
    a.ghi_chu = (a.ghi_chu.strip() + " · " if a.ghi_chu.strip() else "") + f"Chạy tay, theo lời người test: “{a.theo_loi.strip()}”"

def record_run(a, text, all_cases, sm_p):
    if LC_START not in text or LC_END not in text:
        sys.exit('smoke-test.md chưa có mục "Lượt chạy" (cặp dấu LUOT-CHAY): thêm từ khuôn mẫu của skill tao-smoke-test')
    if not a.build.strip():
        sys.exit('Cần --build "<số bản đọc ở chân trang hệ thống>"')
    if not a.ket_qua.strip():
        sys.exit('Cần --ket-qua "1=Đạt,2=Không đạt,..."')
    st = {n: "Chưa chạy" for n in all_cases}
    for part in a.ket_qua.split(","):
        if "=" not in part:
            sys.exit(f"--ket-qua sai ở '{part.strip()}': mỗi mục dạng số=trạng thái")
        n, v = (x.strip() for x in part.split("=", 1))
        if n not in st:
            sys.exit(f"Số {n} không có trong bảng smoke (có: {', '.join(all_cases)})")
        if v not in RUN_STATUSES:
            sys.exit(f"Trạng thái '{v}' không hợp lệ; chọn một trong {RUN_STATUSES}")
        st[n] = v
    doi_chieu_may(a, st, _kst().trang_thai_chay(ROOT, a.du_an, "smoke", a.build), "run-results/smoke.json")
    failed = [n for n in all_cases if st[n] == "Không đạt"]
    blocked = [n for n in all_cases if st[n] == "Bị chặn"]
    not_run = [n for n in all_cases if st[n] in ("Chưa chạy", "Bỏ qua", "Không kết luận")]
    if failed:
        decision = f"Trả build (dừng tại case {failed[0]})"
    elif blocked:
        decision = f"Chưa kết luận (case {', '.join(blocked)} bị chặn, không chạy được)"
    elif not_run:
        decision = f"Chưa kết luận (chưa chạy đủ: case {', '.join(not_run)})"
    else:
        decision = "Nhận build"
    group = {}
    for n in all_cases:
        group.setdefault(st[n], []).append(n)
    result = f"Đạt cả {len(all_cases)}" if list(group) == ["Đạt"] else "; ".join(f"{k}: {', '.join(v)}" for k, v in sorted(group.items(), key=lambda kv: RUN_STATUSES.index(kv[0])))
    warnings = []
    if "Đạt kèm lỗi đã biết" in st.values() and "goại lệ" not in text:
        warnings.append('có case "Đạt kèm lỗi đã biết" nhưng bảng tiêu chí trả build không ghi ngoại lệ nào; kiểm lại')
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    note = (a.ghi_chu.strip() or "—").replace("|", "¦")
    row = f"| {tv.fmt_dt(now)} | {a.build.strip()} | {a.nguoi} | {result} | {decision} | {note} |"
    old_part = text.split(LC_START)[1].split(LC_END)[0]
    old_rows = [l for l in old_part.splitlines() if HISTORY_ROW.match(l)]
    H = ["| Thời điểm | Build (số bản ở chân trang) | Người chạy | Kết quả (số là cột # của bảng) | Quyết định | Ghi chú |", "|---|---|---|---|---|---|", row] + old_rows
    new = re.sub(re.escape(LC_START) + r".*?" + re.escape(LC_END), lambda m: "\n".join([LC_START] + H + [LC_END]), text, flags=re.S)
    sm_p.write_text(new, encoding="utf-8")
    print(f"[ghi-luot] build {a.build.strip()}: {result} -> {decision}")
    for c in warnings:
        print("  (lưu ý)", c)


def latest_run(text):
    if LC_START not in text or LC_END not in text:
        return None
    for l in text.split(LC_START)[1].split(LC_END)[0].splitlines():
        if HISTORY_ROW.match(l):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            return f"{c[0]}, build {c[1]}: {c[3]} -> {c[4]}"
    return "chưa có lượt chạy nào"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["kiem", "chot", "ghi-luot"])
    ap.add_argument("du_an")
    ap.add_argument("-m", "--mo-ta", default="")
    ap.add_argument("--nguoi", default=None)
    ap.add_argument("--build", default="", help="với ghi-luot: số bản đọc ở chân trang hệ thống")
    ap.add_argument("--ket-qua", default="", help="với ghi-luot: 1=Đạt,2=Không đạt,...")
    ap.add_argument("--ghi-chu", default="", help="với ghi-luot: quan sát cụ thể, mã bug...")
    ap.add_argument("--theo-loi", default="", help="với ghi-luot khi chạy TAY (chưa có lượt tự động cùng build): lời người test báo kết quả, nguyên văn")
    ap.add_argument("--ngay", default=None, help="chỉ dùng khi thử: ép ngày, không ghi giờ")
    a = ap.parse_args()
    if getattr(a, "nguoi", "x") is None:
        a.nguoi = _default_author()

    project_dir = ROOT / "testing" / a.du_an
    sm_p = project_dir / "smoke-test.md"
    text = tv.read(sm_p)
    rows, problems, total, outside, all_cases = parse_smoke(text, project_dir)
    if a.lenh == "ghi-luot":
        return record_run(a, text, all_cases, sm_p)
    mm = BASELINE.search(text)
    state = json.loads(mm.group(1)) if mm else {"case": {}}
    cache = {}

    notes = list(outside)
    mx = re.search(r"Thời gian mục tiêu[^|]*\|\s*\*{0,2}(?:khoảng\s*)?(\d+(?:[,.]\d+)?)\s*phút", text)
    if mx and total > float(mx.group(1).replace(",", ".")):
        notes.append(f"Tổng {total:g} phút vượt mục tiêu {mx.group(1)} phút (chưa kể chuẩn bị chung). Chỉ là lưu ý: giữ case nếu cần cho mục đích smoke, ghi lý do")
    keys = [r["key"] for r in rows]
    for k in {k for k in keys if keys.count(k) > 1}:
        problems.append(f"Test case {k} xuất hiện hai lần trong smoke")

    info = {}
    for r in rows:
        f = load_feature(r["rel_dir"], project_dir, cache)
        t = r["tc"]
        if t.lower() not in f["tc_ids"]:
            problems.append(f"Dòng {r['n']}: link tới #{t.lower()} nhưng test-case.md không có thẻ neo này")
        if t not in f["tcs"]:
            info[r["key"]] = dict(st="Test case không còn", doi=[], ma=[])
            continue
        row_cells = f["tcs"][t].get("cot", {})
        if "⚠️" in row_cells.get("Nguồn", ""):
            notes.append(f"Dòng {r['n']} ({r['key']}): test case gốc đánh dấu ⚠️ (hệ thống đang làm khác kết quả mong đợi), smoke sẽ Không đạt cho tới khi sửa; cần cách xử lý ghi ở tiêu chí trả build")
        wrong_input_match = LOCKOUT.search(row_cells.get("Điều kiện trước", ""))
        if wrong_input_match:
            notes.append(f"Dòng {r['n']} ({r['key']}): test case gốc cố ý nhập sai {wrong_input_match.group(1)} lần, có thể kích hoạt giới hạn/khóa tài khoản, không hợp smoke")
        code = f["tcs"][t]["ma"]
        if SIDE_EFFECT.search(row_cells.get("Các bước", "") + " " + row_cells.get("Kết quả mong đợi", "")):
            notes.append(f"Dòng {r['n']} ({r['key']}): test case gốc có tác dụng phụ khó đảo ngược (gửi SMS/email, phê duyệt/từ chối, xóa, thanh toán); chỉ chạy trên môi trường thử và khi người dùng đồng ý")
        if not code:
            notes.append(f"Dòng {r['n']} ({r['key']}): cột Nguồn của test case gốc không có mã requirement nào, truy vết sẽ không bắt được thay đổi requirement")
        base = state["case"].get(r["key"])
        if base is None:
            info[r["key"]] = dict(st="Mới, chưa chốt", doi=[], ma=code)
            continue
        changed = []
        for c in sorted(set(code) | set(base["ma"])):
            current, b = f["cur"].get(c), base["ma"].get(c)
            if current is None and b is not None:
                changed.append(f"{c} (đã bỏ khỏi nguồn)")
            elif b is None and current is not None:
                changed.append(f"{c} (mã mới ở test case)")
            elif current is not None and [current["hash"], current.get("ba_hash")] != list(b):
                changed.append(c)
        edited = base["r"] != row_hash(f, t)
        st = "Cần xem lại" if changed else ("Test case đã sửa" if edited else "Còn đúng")
        if changed and edited:
            st = "Cần xem lại (test case cũng đã sửa)"
        info[r["key"]] = dict(st=st, doi=changed, ma=code)
    for rd, ft in cache.items():
        if ft["nhap"]:
            notes.append(f"{rd}: requirement nháp, chưa BA xác nhận. Lượt chạy đầu là lượt hiệu chuẩn: case Không đạt thì kiểm lại test case trước khi kết luận trả build")
    not_run = sum(1 for r in rows if cache[r["rel_dir"]]["tcs"].get(r["tc"], {}).get("cot", {}).get("Trạng thái") not in ("Đạt", "Không đạt"))
    if not_run:
        notes.append(f"{not_run}/{len(rows)} case gốc chưa chạy thật: kết quả mong đợi chưa được kiểm trên hệ thống")
    removed = [k for k in state["case"] if k not in keys]

    if a.lenh == "chot":
        if not a.mo_ta.strip():
            sys.exit('Cần -m "đã làm gì" để ghi vào lịch sử.')
        if problems:
            print("Chưa chốt được, còn vấn đề:")
            for p in problems:
                print(" -", p)
            sys.exit(1)
        now = None if a.ngay else datetime.datetime.now().astimezone()
        now_iso = now.isoformat(timespec="seconds") if now else None
        today = a.ngay or now.date().isoformat()
        added = [k for k in keys if k not in state["case"]]
        review = [k for k in keys if info[k]["st"].startswith(("Cần xem lại", "Test case đã sửa"))]
        new_baseline = {}
        for r in rows:
            f = cache[r["rel_dir"]]
            code_hashes = {c: [f["cur"][c]["hash"], f["cur"].get(c, {}).get("ba_hash")] for c in f["tcs"][r["tc"]]["ma"] if c in f["cur"]}
            new_baseline[r["key"]] = dict(r=row_hash(f, r["tc"]), ma=code_hashes)
        kind = "Cập nhật" if HISTORY_ROW.search(text.split(LS_START)[-1]) else "Tạo"
        change_notes = []
        if added and kind != "Tạo":
            change_notes.append("thêm " + ", ".join(added))
        if review:
            change_notes.append("xem lại/sửa " + ", ".join(review))
        if removed:
            change_notes.append("bỏ " + ", ".join(removed))
        history_text = a.mo_ta.strip() + (f" ({'; '.join(change_notes)})" if change_notes else "")
        e = dict(commit_goc=tv.git("rev-parse", "--short", "HEAD") or None, chua_commit=bool(tv.git("status", "--porcelain")))
        new_row = f"| {tv.fmt_dt(now_iso, today)} | {kind} | {a.nguoi} | {history_text} | {len(rows)} case · {total:g} phút | {tv.fmt_commit(e)} |"
        info = {k: dict(st="Còn đúng", doi=[], ma=v["ma"]) for k, v in info.items()}
        removed = []
        write_smoke_file(sm_p, text, rows, info, cache, project_dir, new_baseline, new_row)

    cnt = {}
    for i in info.values():
        k = i["st"].split(" (")[0]
        cnt[k] = cnt.get(k, 0) + 1
    print(f"[{a.lenh}] {a.du_an}/smoke-test.md: {len(rows)} case, {total:g} phút ước lượng; " + ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())))
    todo = [r for r in rows if info[r["key"]]["st"] != "Còn đúng"]
    for r in todo:
        i = info[r["key"]]
        print(f"  - Dòng {r['n']} ({r['key']}): {i['st']}" + (f" — đổi {', '.join(i['doi'])}" if i["doi"] else ""))
    last_run = latest_run(text)
    if last_run and a.lenh == "kiem":
        print(f"  Lượt chạy gần nhất: {last_run}")
    for k in removed:
        print(f"  - {k}: đã bỏ khỏi smoke")
    for p in problems:
        print("  !", p)
    for p in notes:
        print("  (lưu ý)", p)
    if a.lenh == "kiem" and (todo or removed or problems):
        sys.exit(1)


if __name__ == "__main__":
    main()
