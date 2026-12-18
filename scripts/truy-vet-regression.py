#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Truy vết bộ regression (testing/<dự-án>/regression-test.md) về test case gốc và requirement.

Dùng:
  python -X utf8 scripts/truy-vet-regression.py kiem <dự-án>
      CHỈ ĐỌC, in gọn vài dòng. So requirement và test case hiện tại với mốc đã chốt, rồi báo:
      - mã requirement đã đổi, và case nào dựa vào mã đó thuộc Tầng 1 hay vùng nào của Tầng 2
        (đó là gợi ý "đợt này nên chạy Tầng 1 + các vùng này");
      - test case đã sửa, test case mới chưa xếp tầng/vùng, test case không còn;
      - vấn đề cấu trúc (link hỏng, case trùng, case chưa thuộc tầng/vùng nào).
      Thoát mã 1 nếu có việc cần làm.
  python -X utf8 scripts/truy-vet-regression.py ghi-luot <dự-án> --tang "Tầng 1" --build "1.3.0" --ket-qua "dang-nhap/TC-005=Đạt,..." [--ghi-chu "..."]
      Ghi MỘT lượt chạy của một tầng vào mục "Lượt chạy" (case của tầng không nêu = Chưa chạy). Chỉ ghi khối này.
  python -X utf8 scripts/truy-vet-regression.py chot <dự-án> -m "đã làm gì" [--nguoi "Tên"]  (mặc định: .nguoi-test)
      Chốt mốc mới: "bộ regression hiện tại đã khớp test case và requirement hiện tại". Ghi dòng lịch sử,
      làm mới mục Truy vết (vùng -> mã requirement) và mốc. Chốt SAU khi đã chốt truy vết từng tính năng.

CHỈ MỘT FILE regression. Nguồn sự thật là bảng có tiêu đề '| Tầng | Vùng | Mã case gốc ...':
  - Tầng 1: mỗi dòng một case; Tầng 2: mỗi dòng một vùng, ô Mã case gốc chứa nhiều link; Tầng 3: một dòng, không link
    (Tầng 3 = toàn bộ test case của các tính năng đã làm truy vết, nên không liệt kê).
  - Link dạng [Tên module · TC-005](thư-mục/test-case.md#tc-005).
Mọi test case của mọi tính năng có truy-vet-cau-hinh.json phải thuộc Tầng 1 hoặc một vùng của Tầng 2; case mới thêm vào
test-case.md mà chưa xếp thì `kiem` báo vấn đề. Cách tính "đổi" dùng lại hàm của scripts/truy-vet.py và truy-vet-smoke.py.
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

spec = importlib.util.spec_from_file_location("truy_vet_smoke", ROOT / "scripts" / "truy-vet-smoke.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)
tv = sm.tv

TV_START = "<!-- TRUY-VET:BAT-DAU (tự sinh bởi scripts/truy-vet-regression.py, không sửa tay) -->"
TV_END = "<!-- TRUY-VET:KET-THUC -->"
LS_START = "<!-- LICH-SU:BAT-DAU (tự sinh bởi scripts/truy-vet-regression.py, không sửa tay) -->"
LS_END = "<!-- LICH-SU:KET-THUC -->"
LC_START = "<!-- LUOT-CHAY:BAT-DAU (tự sinh bởi scripts/truy-vet-regression.py ghi-luot, không sửa tay) -->"
LC_END = "<!-- LUOT-CHAY:KET-THUC -->"
RUN_STATUSES = ("Đạt", "Đạt kèm ý phụ sai", "Không đạt", "Không kết luận", "Bị chặn", "Bỏ qua", "Chưa chạy")
BASELINE = re.compile(r"<!-- REGRESSION-MOC: (\{.*?\}) -->")
HISTORY_ROW = sm.HISTORY_ROW
LINK = sm.LINK
TIERS = ("Tầng 1", "Tầng 2", "Tầng 3")
LOCKOUT = sm.LOCKOUT


def parse_regression(text, project_dir):
    """Đọc bảng tầng -> (danh sách dòng, vấn đề). Mỗi dòng: tang, vung, cases=[(rel_dir, TC, nhãn)]."""
    names, rows, problems = None, [], []
    for line in text.splitlines():
        if names is None:
            if line.startswith("| Tầng | Vùng |"):
                names = tv.cells(line)
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        if re.match(r"^\|\s*-", line):
            continue
        c = tv.cells(line)
        if len(c) != len(names):
            problems.append(f"Dòng '{c[0]} · {c[1] if len(c) > 1 else ''}': có {len(c)} ô, tiêu đề có {len(names)} cột")
            continue
        d = dict(zip(names, c))
        tier = d["Tầng"]
        if tier not in TIERS:
            problems.append(f"Cột Tầng chỉ được ghi {TIERS}, hiện là '{tier}'")
            continue
        cases = []
        for m in LINK.finditer(d["Mã case gốc"]) if "Mã case gốc" in d else []:
            rd = (project_dir / m.group(2)).resolve().parent.relative_to(project_dir).as_posix()
            cases.append((rd, m.group(3).upper(), m.group(1)))
        if tier == "Tầng 3" and cases:
            problems.append("Dòng Tầng 3 không được liệt kê case (Tầng 3 = toàn bộ test case)")
        if tier == "Tầng 1" and len(cases) != 1:
            problems.append(f"Tầng 1 mỗi dòng một case, dòng '{d['Vùng']}' có {len(cases)} link")
        if tier == "Tầng 2" and not cases:
            problems.append(f"Dòng Tầng 2 '{d['Vùng']}' chưa có link case nào")
        rows.append(dict(tang=tier, vung=d["Vùng"], cases=cases, text=line))
    if names is None:
        sys.exit("Không thấy bảng tầng (tiêu đề '| Tầng | Vùng | Mã case gốc | ...')")
    if not any(r["tang"] == "Tầng 3" for r in rows):
        problems.append("Thiếu dòng Tầng 3 (toàn bộ), dù chỉ đề xuất khi có lý do")
    return rows, problems


def universe(project_dir):
    return [d.name for d in sorted(project_dir.iterdir()) if d.is_dir() and (d / "truy-vet-cau-hinh.json").exists()]


def snapshot(f):
    return dict(codes={c: [v["hash"], v.get("ba_hash")] for c, v in f["cur"].items()},
                tc={t: sm.row_hash(f, t) for t in f["tcs"]})


def code_changed(f, base):
    ch = set()
    for c in set(f["cur"]) | set(base["codes"]):
        current, b = f["cur"].get(c), base["codes"].get(c)
        if (current is None) != (b is None) or (current is not None and [current["hash"], current.get("ba_hash")] != list(b)):
            ch.add(c)
    return ch


def write_regression_file(path, text, rows, cache, new_baseline, new_row, project_dir):
    grouped = {}
    for r in rows:
        if r["tang"] == "Tầng 3":
            continue
        g = grouped.setdefault((r["tang"], r["vung"]), dict(n=0, ma=set()))
        for rd, t, _ in r["cases"]:
            g["n"] += 1
            g["ma"].update((rd, c) for c in cache[rd]["tcs"][t]["ma"])
    T = ["| Tầng | Vùng | Số case | Mã requirement mà các case dựa vào (bấm để mở đúng dòng trong tài liệu) |", "|---|---|---|---|"]
    for (tier, area), g in grouped.items():
        codes = "<br>".join(sm.link_code(cache[rd], c, project_dir) for rd, c in sorted(g["ma"], key=lambda x: (x[0], x[1]))) or "—"
        T.append(f"| {tier} | {area} | {g['n']} | {codes} |")
    new = re.sub(re.escape(TV_START) + r".*?" + re.escape(TV_END), lambda m: "\n".join([TV_START] + T + [TV_END]), text, flags=re.S)
    old_rows = [l for l in new.split(LS_START)[1].split(LS_END)[0].splitlines() if HISTORY_ROW.match(l)]
    H = ["| Thời điểm | Việc | Người | Nội dung | Số case Tầng 1 · Tầng 2 · tất cả | Commit |", "|---|---|---|---|---|---|", new_row] + old_rows
    new = re.sub(re.escape(LS_START) + r".*?" + re.escape(LS_END), lambda m: "\n".join([LS_START] + H + [LS_END]), new, flags=re.S)
    baseline = "<!-- REGRESSION-MOC: " + json.dumps(dict(f=new_baseline), ensure_ascii=False, separators=(",", ":")) + " -->"
    new = BASELINE.sub(lambda m: baseline, new) if BASELINE.search(new) else new.replace(LS_END, LS_END + "\n" + baseline, 1)
    c = new_row.strip().strip("|").split("|")
    updated_line = f"| Cập nhật lần cuối | {c[0].strip()} ({c[1].strip().lower()}: {c[3].strip()}) |"
    if re.search(r"^\| Cập nhật lần cuối \|.*$", new, flags=re.M):
        new = re.sub(r"^\| Cập nhật lần cuối \|.*$", lambda m: updated_line, new, flags=re.M)
    else:
        new = re.sub(r"^(\| Ngày lập \|.*)$", lambda m: m.group(1) + "\n" + updated_line, new, count=1, flags=re.M)
    path.write_text(new, encoding="utf-8")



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

def record_run(a, text, rows, rg_p):
    """Ghi MỘT lượt chạy của một tầng vào mục "Lượt chạy" (không đụng mốc và lịch sử)."""
    if LC_START not in text:
        sys.exit('regression-test.md chưa có mục "Lượt chạy" (cặp dấu LUOT-CHAY): thêm từ khuôn mẫu của skill de-xuat-regression')
    if not a.build.strip() or not a.ket_qua.strip() or a.tang not in TIERS:
        sys.exit('Cần --tang "Tầng 1|Tầng 2|Tầng 3", --build "<số bản>" và --ket-qua "dang-nhap/TC-005=Đạt,..."')
    targets = [f"{rd}/{t}" for r in rows if r["tang"] == a.tang for rd, t, _ in r["cases"]]
    st = {}
    for part in a.ket_qua.split(","):
        if "=" not in part:
            sys.exit(f"--ket-qua sai ở '{part.strip()}': mỗi mục dạng <tính-năng>/<TC-xxx>=<trạng thái>")
        k, v = (x.strip() for x in part.split("=", 1))
        k = k.rsplit("/", 1)[0] + "/" + k.rsplit("/", 1)[1].upper()
        if v not in RUN_STATUSES:
            sys.exit(f"Trạng thái '{v}' không hợp lệ; chọn một trong {RUN_STATUSES}")
        if k not in targets and a.tang != "Tầng 3":
            sys.exit(f"{k} không thuộc {a.tang} trong bảng (thuộc: {', '.join(targets) or 'không có'})")
        st[k] = v
    for k in targets:
        st.setdefault(k, "Chưa chạy")
    may = {}
    for k in st:
        rd, _, tc = k.partition("/")
        for so, v in _kst().trang_thai_chay(ROOT, a.du_an, rd, a.build).items():
            if f"TC-{int(so):03d}" == tc:
                may[k] = v
    doi_chieu_may(a, st, may, "run-results/<tính-năng>.json")
    try:  # tên hiển thị của tính năng, theo dự án (testing/<dự-án>/ten-tinh-nang.json)
        feature_names = json.loads((ROOT / "testing" / a.du_an / "ten-tinh-nang.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        feature_names = {}
    group = {}
    for k in targets:
        rd, _, tc = k.partition("/")
        group.setdefault(st[k], []).append(f"{feature_names[rd]} {tc}" if rd in feature_names else k)
    result = "; ".join(f"{k} ({len(v)}): {', '.join(v)}" for k, v in sorted(group.items(), key=lambda kv: RUN_STATUSES.index(kv[0])))
    bad = [k for k in ("Không đạt", "Bị chặn") if k in group]
    unfinished = [k for k in ("Không kết luận", "Chưa chạy", "Bỏ qua") if k in group]
    decision = "Có case không đạt" if "Không đạt" in group else ("Chưa kết luận hết" if unfinished or "Bị chặn" in group else "Đạt toàn bộ")
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    row = f"| {tv.fmt_dt(now)} | {a.tang} | {a.build.strip()} | {a.nguoi} | {result} | {decision} | {(a.ghi_chu.strip() or '—').replace('|', '¦')} |"
    old_rows = [l for l in text.split(LC_START)[1].split(LC_END)[0].splitlines() if HISTORY_ROW.match(l)]
    H = ["| Thời điểm | Phạm vi | Build (số bản ở chân trang) | Người chạy | Kết quả | Kết luận | Ghi chú |", "|---|---|---|---|---|---|---|", row] + old_rows
    rg_p.write_text(re.sub(re.escape(LC_START) + r".*?" + re.escape(LC_END), lambda m: "\n".join([LC_START] + H + [LC_END]), text, flags=re.S), encoding="utf-8")
    print(f"[ghi-luot] {a.tang}, build {a.build.strip()}: {decision}")


def latest_run(text):
    if LC_START not in text:
        return None
    for l in text.split(LC_START)[1].split(LC_END)[0].splitlines():
        if HISTORY_ROW.match(l):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            return f"{c[0]}, {c[1]}, build {c[2]}: {c[5]}"
    return "chưa có lượt chạy nào"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["kiem", "chot", "ghi-luot"])
    ap.add_argument("du_an")
    ap.add_argument("-m", "--mo-ta", default="")
    ap.add_argument("--nguoi", default=None)
    ap.add_argument("--tang", default="", help="với ghi-luot: Tầng 1, Tầng 2 hoặc Tầng 3")
    ap.add_argument("--build", default="", help="với ghi-luot: số bản đọc ở chân trang hệ thống")
    ap.add_argument("--ket-qua", default="", help="với ghi-luot: dang-nhap/TC-005=Đạt,gio-hang/TC-001=Không đạt,...")
    ap.add_argument("--ghi-chu", default="", help="với ghi-luot: quan sát cụ thể, mã bug...")
    ap.add_argument("--theo-loi", default="", help="với ghi-luot khi chạy TAY (chưa có lượt tự động cùng build): lời người test báo kết quả, nguyên văn")
    ap.add_argument("--ngay", default=None, help="chỉ dùng khi thử: ép ngày, không ghi giờ")
    a = ap.parse_args()
    if getattr(a, "nguoi", "x") is None:
        a.nguoi = _default_author()

    project_dir = ROOT / "testing" / a.du_an
    rg_p = project_dir / "regression-test.md"
    text = tv.read(rg_p)
    rows, problems = parse_regression(text, project_dir)
    if a.lenh == "ghi-luot":
        return record_run(a, text, rows, rg_p)
    mm = BASELINE.search(text)
    state = json.loads(mm.group(1)) if mm else {"f": {}}
    cache, notes = {}, []

    loc, counts, row_text = {}, {}, {}
    try:   # dự án đã chốt hệ thống không khóa tài khoản khi nhập sai (auto-config.json, login.lockout = false)
        no_lockout = json.loads((project_dir / "auto-config.json").read_text(encoding="utf-8")).get("login", {}).get("lockout") is False
    except (OSError, ValueError):
        no_lockout = False
    for r in rows:
        for rd, t, _ in r["cases"]:
            k = f"{rd}/{t}"
            if k in loc:
                problems.append(f"Test case {k} xuất hiện hai lần ({loc[k][0]} · {loc[k][1]} và {r['tang']} · {r['vung']})")
            loc[k] = (r["tang"], r["vung"])
            row_text[k] = r.get("text", "")
            counts[r["tang"]] = counts.get(r["tang"], 0) + 1
    feats = universe(project_dir)
    for rd in feats:
        sm.load_feature(rd, project_dir, cache)
    for k, (tier, area) in loc.items():
        rd, t = k.rsplit("/", 1)
        if rd not in cache:
            problems.append(f"{k}: tính năng chưa có truy-vet-cau-hinh.json")
        elif t not in cache[rd]["tcs"]:
            problems.append(f"{k} ({tier} · {area}): test case không còn trong test-case.md, bỏ khỏi bảng hoặc đổi mã")
        elif t.lower() not in cache[rd]["tc_ids"]:
            problems.append(f"{k}: test-case.md không có thẻ neo #{t.lower()}")

    missing, added, edited, code_hits = [], [], [], {}
    for rd, f in cache.items():
        base = state["f"].get(rd)
        for t in f["tcs"]:
            k = f"{rd}/{t}"
            if k not in loc:
                missing.append(k)
            if base is not None and t not in base["tc"]:
                added.append(k)
            elif base is not None and base["tc"][t] != sm.row_hash(f, t) and k in loc:
                edited.append(k)
        if base is None:
            continue
        ch = code_changed(f, base)
        if ch:
            for t, v in f["tcs"].items():
                hit = sorted(set(v["ma"]) & ch)
                if hit:
                    code_hits[f"{rd}/{t}"] = hit
        code_hits[f"__ma__{rd}"] = sorted(ch)
        if f["nhap"]:
            notes.append(f"{rd}: requirement nháp, chưa BA xác nhận; case Không đạt thì kiểm lại test case trước khi kết luận")
    for k in missing:
        problems.append(f"{k}: chưa xếp vào Tầng 1 hoặc vùng nào của Tầng 2 (thêm vào bảng; Tầng 3 tự gồm mọi case)")
    for k, (tier, area) in loc.items():
        rd, t = k.rsplit("/", 1)
        if rd not in cache or t not in cache[rd]["tcs"]:
            continue
        row_cells = cache[rd]["tcs"][t].get("cot", {})
        if tier == "Tầng 1":
            if "⚠️" in row_cells.get("Nguồn", ""):
                notes.append(f"{k} (Tầng 1): test case gốc đánh dấu ⚠️ (hệ thống đang làm khác kết quả mong đợi); cần cách xử lý ghi ở bảng Tầng 1")
            wrong_input_match = LOCKOUT.search(row_cells.get("Điều kiện trước", ""))
            if wrong_input_match:
                notes.append(f"{k} (Tầng 1): cố ý nhập sai {wrong_input_match.group(1)} lần, có thể kích hoạt khóa/chặn, không hợp Tầng 1")
            if sm.SIDE_EFFECT.search(row_cells.get("Các bước", "") + " " + row_cells.get("Kết quả mong đợi", "")):
                notes.append(f"{k} (Tầng 1): có tác dụng phụ khó đảo ngược (gửi SMS/email, phê duyệt/từ chối, xóa, thanh toán)")
        if tier == "Tầng 2" and not no_lockout:
            wrong_input_match = LOCKOUT.search(row_cells.get("Điều kiện trước", ""))
            if wrong_input_match and int(wrong_input_match.group(1)) >= 2 and "tự chạy tay" not in row_text.get(k, ""):
                problems.append(f"{k} (Tầng 2 · {area}): cố ý nhập sai {wrong_input_match.group(1)} lần, có thể khóa tài khoản: dòng vùng phải ghi "
                                "\"người dùng tự chạy tay\" (chỉ được chạy tự động khi auto-config.json của dự án ghi login.lockout = false)")
    not_run = sum(1 for k in loc if k.rsplit('/', 1)[0] in cache and cache[k.rsplit('/', 1)[0]]["tcs"].get(k.rsplit('/', 1)[1], {}).get("cot", {}).get("Trạng thái") not in ("Đạt", "Không đạt"))
    if not_run:
        notes.append(f"{not_run}/{len(loc)} case trong bảng chưa chạy thật: kết quả mong đợi chưa được kiểm trên hệ thống")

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
        kind = "Cập nhật" if HISTORY_ROW.search(text.split(LS_START)[-1]) else "Tạo"
        change_notes = []
        if added and kind != "Tạo":
            change_notes.append("thêm " + ", ".join(added))
        review = sorted({k for k in code_hits if not k.startswith("__ma__")} | set(edited))
        review = [k for k in review if k in loc]
        if review:
            change_notes.append("xem lại/sửa " + ", ".join(review))
        history_text = a.mo_ta.strip() + (f" ({'; '.join(change_notes)})" if change_notes else "")
        e = dict(commit_goc=tv.git("rev-parse", "--short", "HEAD") or None, chua_commit=bool(tv.git("status", "--porcelain")))
        total = sum(1 for k in (f"{rd}/{t}" for rd, f in cache.items() for t in f["tcs"]))
        new_row = f"| {tv.fmt_dt(now_iso, today)} | {kind} | {a.nguoi} | {history_text} | {counts.get('Tầng 1', 0)} · {sum(v for k, v in counts.items() if k == 'Tầng 2')} · {total} | {tv.fmt_commit(e)} |"
        write_regression_file(rg_p, text, rows, cache, {rd: snapshot(f) for rd, f in cache.items()}, new_row, project_dir)
        print(f"[chot] {a.du_an}/regression-test.md: đã ghi mốc, lịch sử và mục Truy vết")
        return

    if not state["f"]:
        problems.append("Chưa có mốc (chưa chốt lần nào): chạy `chot` sau khi bảng đã xong")
    n_bug = len(re.findall(r"\| Bug lọt production ", text))
    print(f"[kiem] {a.du_an}/regression-test.md: Tầng 1 {counts.get('Tầng 1', 0)} case, Tầng 2 {counts.get('Tầng 2', 0)} case, tất cả {sum(len(f['tcs']) for f in cache.values())} case"
          + (f"; {n_bug} dòng có case sinh từ bug lọt production" if n_bug else ""))
    todo = False
    last_run = latest_run(text)
    if last_run:
        print(f"  Lượt chạy gần nhất: {last_run}")
    for rd in feats:
        ch = code_hits.get(f"__ma__{rd}", [])
        if ch:
            print(f"  Mã requirement đã đổi ở {rd}: {', '.join(ch)}")
    hit = {k: v for k, v in code_hits.items() if not k.startswith("__ma__")}
    if hit:
        todo = True
        run_areas, t1 = {}, []
        for k, code in sorted(hit.items()):
            where = loc.get(k)
            if where is None:
                print(f"  - {k}: dựa vào {', '.join(code)} (chưa xếp tầng/vùng)")
            elif where[0] == "Tầng 1":
                t1.append(k)
                print(f"  - {k} (Tầng 1): dựa vào {', '.join(code)}: cần xem lại")
            else:
                run_areas.setdefault(where[1], []).append(k)
                print(f"  - {k} ({where[0]} · {where[1]}): dựa vào {', '.join(code)}: cần xem lại")
        print("  Gợi ý phạm vi đợt này (suy ra từ requirement đổi, không phải từ build): Tầng 1" + (" + vùng " + "; ".join(run_areas) if run_areas else ""))
    for k in edited:
        todo = True
        print(f"  - {k} ({loc[k][0]} · {loc[k][1]}): test case đã sửa")
    for k in added:
        todo = True
        print(f"  - {k}: test case mới, chưa chốt")
    for p in problems:
        print("  !", p)
    for p in notes:
        print("  (lưu ý)", p)
    if todo or problems:
        sys.exit(1)
    print("  Còn đúng: không mã requirement hay test case nào đổi so với mốc")


if __name__ == "__main__":
    main()
