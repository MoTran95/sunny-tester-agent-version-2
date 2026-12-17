#!/usr/bin/env python3
"""Kiểm SỰ THẬT ở các tệp AI viết sau bước khám phá: mọi câu nguyên văn phải có ở nguồn máy ghi hoặc nguồn yêu cầu.

  - Bug (testing/<dự-án>/<tính-năng>/bug/BUG-nnn.md):
      * "## Kết quả thực tế": câu trong `…` / “…” (dạng chữ hiển thị) phải có trong kết quả máy ghi khi chạy test
        (run-results: ý kiểm, ghi chú, chú thích ảnh lỗi; result-*.json) hoặc chữ máy chụp (.chup.json) của tính năng.
      * "## Kết quả mong đợi": câu nguyên văn phải có trong ô "Kết quả mong đợi" của test case nêu ở "## Test case liên quan".
  - Nguồn tay: lời người test ghi nguyên văn bằng scripts/loi-nguoi-test.py (bug từ ghi chú thô, test case chạy tay);
    dùng nguồn này thì bug / ô Kết quả thực tế phải ghi "theo lời người test".
  - Test case (testing/<dự-án>/<tính-năng>/test-case.md):
      * câu nguyên văn ở "Kết quả mong đợi" phải có nguồn: SRS của tính năng, bảng soát requirement, câu hỏi/câu trả lời BA;
      * ô "Trạng thái" có kết luận (Đạt, Không đạt…) phải đúng trạng thái của ca đó ở lượt chạy mới nhất (run-results).
  - Sơ đồ khám phá (evidence/.../_src/so-do/*.json): kiểm trong scripts/kiem-bang-chung-srs.py (kiem_so_do).
Dùng: python -X utf8 scripts/kiem-su-that.py <tệp> [...]   (hook-kiem.py gọi kiem_tep)
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUSES = ("Đạt kèm lỗi đã biết", "Đạt kèm ý phụ sai", "Không đạt", "Không kết luận", "Đạt")


def _kbc(goc):
    spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cau_nguyen_van(text, k):
    """Câu nguyên văn dạng chữ hiển thị trong `…` / “…”."""
    out = []
    for a, b in re.findall(r"`([^`]+)`|“([^”]+)”", text):
        c = k.chuan(a or b)
        if k.la_chu_hien(c) and c not in out:
            out.append(c)
    return out


def muc(md, ten):
    m = re.search(rf"^##\s+{re.escape(ten)}\s*$(.*?)(?=^##\s|\Z)", md, flags=re.M | re.S)
    return m.group(1) if m else ""


def du_lieu_chay(goc, du_an):
    """Mọi chữ máy ghi khi chạy test của dự án: {mã ca 'tinh-nang/tc-008' hoặc số: chữ}, và chữ chung."""
    k = _kbc(goc)
    chu = []
    for f in (Path(goc) / "testing" / du_an / "run-results").glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for run in d.get("runs", []):
            for r in run.get("results", {}).values():
                chu.append(r.get("note", ""))
                chu += [a.get("title", "") + "\n" + a.get("note", "") for a in r.get("actual", [])]
                chu += list(r.get("evidence_error_captions", {}).values())
    for f in (Path(goc) / "evidence" / du_an / "chay-test").glob("result-*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for r in (d.get("results") or d.get("cases") or []):
            chu.append(r.get("reason", ""))
            chu += [c.get("title", "") + "\n" + c.get("note", "") for c in r.get("checks", [])]
            chu += list(r.get("error_image_captions", {}).values())
    for kem in (Path(goc) / "evidence" / du_an).rglob("*.chup.json"):
        dl, _ = k.doc_chup(Path(str(kem)[:-len(".chup.json")]))
        if dl:
            chu.append(dl["chu"])
    return k.chuan("\n".join(chu).replace("`", ""))


def dong_tc(goc, du_an, tinh_nang):
    """{TC-008: {tên cột: ô}} từ test-case.md."""
    f = Path(goc) / "testing" / du_an / tinh_nang / "test-case.md"
    kq, cot = {}, None
    if not f.exists():
        return kq
    for d in f.read_text(encoding="utf-8").splitlines():
        if d.startswith("| Mã |"):
            cot = [c.strip() for c in re.split(r"(?<!\\)\|", d)[1:-1]]
        elif cot and re.search(r'id="tc-\d+"', d):
            o = [c.strip() for c in re.split(r"(?<!\\)\|", d)[1:-1]]
            ma = re.search(r"TC-\d+", o[0])
            if ma:
                kq[ma.group(0)] = dict(zip(cot, o))
    return kq


def _gio(t):
    """"2026-11-26 21:54:54" và "2026-11-26T21:54:54+07:00" về cùng dạng để so trước sau (giờ máy người test)."""
    return str(t).replace("T", " ")[:19]


def loi_nguoi_test(goc, du_an, tn):
    """Lời người test do scripts/loi-nguoi-test.py ghi nguyên văn (nguồn cho bug, test case chạy tay)."""
    f = Path(goc) / "testing" / du_an / tn / "loi-nguoi-test.json"
    try:
        return [x for x in json.loads(f.read_text(encoding="utf-8")) if x.get("ghi_boi") == "loi-nguoi-test.py"] if f.exists() else []
    except ValueError:
        return []


def kiem_bug(goc, rel):
    k = _kbc(goc)
    m = re.match(r"testing/([^/]+)/([^/]+)/bug/(BUG-\d+)\.md$", rel)
    md = (Path(goc) / rel).read_text(encoding="utf-8")
    loi = []
    chay = du_lieu_chay(goc, m.group(1))
    tay = k.chuan("\n".join(x["noi_dung"] for x in loi_nguoi_test(goc, m.group(1), m.group(2))).replace("`", ""))
    thuc_te = muc(md, "Kết quả thực tế")
    for c in cau_nguyen_van(thuc_te, k):
        if c in chay:
            continue
        if c in tay:
            if "theo lời người test" not in thuc_te.lower():
                loi.append(f"{rel}: \"{c}\" lấy từ lời người test (không do máy ghi): mục Kết quả thực tế phải ghi rõ "
                           f"\"theo lời người test\" để Dev biết nguồn.")
            continue
        loi.append(f"{rel}: \"{c}\" ở Kết quả thực tế không có trong điều máy ghi (run-results, result-*.json, .chup.json) "
                   f"cũng không có trong lời người test đã ghi (scripts/loi-nguoi-test.py). Chép đúng câu máy ghi, hoặc ghi "
                   f"nguyên văn lời người test bằng script rồi mới viết.")
    tc = dong_tc(goc, m.group(1), m.group(2))
    ma_tc = re.findall(r"TC-\d+", muc(md, "Test case liên quan"))
    mong = k.chuan(" ".join(tc.get(x, {}).get("Kết quả mong đợi", "") for x in ma_tc).replace("`", ""))
    if ma_tc and mong:
        for c in cau_nguyen_van(muc(md, "Kết quả mong đợi"), k):
            if c not in mong:
                loi.append(f"{rel}: \"{c}\" ở Kết quả mong đợi không có trong ô Kết quả mong đợi của {', '.join(ma_tc)}.")
    return loi


def check_test_case(goc, rel):
    k = _kbc(goc)
    m = re.match(r"testing/([^/]+)/([^/]+)/test-case\.md$", rel)
    du_an, tn = m.group(1), m.group(2)
    nguon = []
    for f in [Path(goc) / "srs" / du_an / f"{tn}.md"] + [p for p in (Path(goc) / "testing" / du_an / tn).glob("*.md")
                                                       if p.name not in ("test-case.md", "ket-qua-test-case.md")]:
        if f.exists():
            nguon.append(f.read_text(encoding="utf-8"))
    nguon = k.chuan("\n".join(nguon).replace("`", "").replace("“", "").replace("”", ""))
    loi = []
    moi_nhat = ket_qua_moi_nhat(goc, du_an, tn)
    tay = {}
    for x in loi_nguoi_test(goc, du_an, tn):   # lời người test mới nhất cho từng TC có báo trạng thái
        if x.get("ve", "").startswith("TC-") and x.get("trang_thai"):
            tay[x["ve"]] = x
    for ma, o in dong_tc(goc, du_an, tn).items():
        for c in cau_nguyen_van(o.get("Kết quả mong đợi", ""), k):
            if nguon and c not in nguon:
                loi.append(f"{rel} {ma}: câu mong đợi \"{c}\" không có ở SRS, bảng soát hay câu trả lời BA: không rõ nguồn. "
                           f"Ghi đúng câu trong nguồn, hoặc đặt câu hỏi cho BA.")
        tt = k.bo_dinh_dang(o.get("Trạng thái", ""))
        ket = next((t for t in STATUSES if t in tt), None)
        x = tay.get(ma)
        if ket and x and (ma not in moi_nhat or _gio(x["thoi_gian"]) >= _gio(moi_nhat[ma][2])):   # chạy tay, sau lượt máy (nếu có)
            if x["trang_thai"] != ket:
                loi.append(f"{rel} {ma}: ô Trạng thái ghi \"{ket}\" nhưng người test báo \"{x['trang_thai']}\" "
                           f"(“{x['noi_dung'][:80]}”).")
            elif "người test" not in k.bo_dinh_dang(o.get("Kết quả thực tế", "")).lower():
                loi.append(f"{rel} {ma}: trạng thái lấy từ lời người test (chạy tay): ô Kết quả thực tế phải ghi rõ "
                           f"\"theo lời người test\".")
            continue
        if ket and ma in moi_nhat and moi_nhat[ma][0] != ket:
            loi.append(f"{rel} {ma}: ô Trạng thái ghi \"{ket}\" nhưng lượt chạy mới nhất máy ghi ({moi_nhat[ma][1]}) là "
                       f"\"{moi_nhat[ma][0]}\". Chép đúng kết quả máy ghi.")
        elif ket and ma not in moi_nhat:
            loi.append(f"{rel} {ma}: ô Trạng thái ghi \"{ket}\" nhưng chưa có lượt chạy máy ghi (run-results) hay lời người test "
                       f"(scripts/loi-nguoi-test.py --ve {ma} --trang-thai ...) cho ca này.")
    return loi


def ket_qua_moi_nhat(goc, du_an, tn):
    """{TC-xxx: (trạng thái, nơi ghi)} của lượt chạy mới nhất có ca đó, gộp bộ theo tính năng, smoke, regression."""
    thu_muc = Path(goc) / "testing" / du_an
    map_bo = {}   # (bộ, số dòng) -> TC của tính năng tn
    for bo, tep in (("smoke", "smoke-test.md"), ("regression", "regression-test.md")):
        f = thu_muc / tep
        if f.exists():
            for d in f.read_text(encoding="utf-8").splitlines():
                m = re.match(r"^\|\s*(\d+)\s*\|.*?\(" + re.escape(tn) + r"/test-case\.md#tc-(\d+)\)", d)
                if m:
                    map_bo[(bo, m.group(1))] = f"TC-{int(m.group(2)):03d}"
    gom = {}
    for f in (thu_muc / "run-results").glob("*.json"):
        bo = f.stem
        try:
            runs = json.loads(f.read_text(encoding="utf-8")).get("runs", [])
        except Exception:
            continue
        for run in runs:
            for so, r in run.get("results", {}).items():
                if r.get("status") not in STATUSES:
                    continue
                if bo == tn:
                    ma = f"TC-{int(so):03d}"
                elif bo.startswith("regression"):
                    ma = map_bo.get(("regression", so))
                else:
                    ma = map_bo.get((bo, so))
                if ma:
                    moc = (str(run.get("timestamp", "")), f"run-results/{f.name} lượt {run.get('number')}, build {run.get('build')}")
                    if ma not in gom or moc[0] >= gom[ma][2]:
                        gom[ma] = (r["status"], moc[1], moc[0])
    return gom   # (trạng thái, nơi ghi, thời điểm)


def kiem_tep(goc, rel):
    rel = rel.replace("\\", "/")
    if re.match(r"testing/[^/]+/[^/]+/bug/BUG-\d+\.md$", rel):
        return kiem_bug(goc, rel)
    if re.match(r"testing/[^/]+/[^/]+/test-case\.md$", rel):
        return check_test_case(goc, rel)
    return []


def trang_thai_chay(goc, du_an, suite, build):
    """{số dòng: trạng thái} của lượt chạy MỚI NHẤT cùng build trong run-results/<suite>.json (rỗng nếu chưa có)."""
    f = Path(goc) / "testing" / du_an / "run-results" / f"{suite}.json"
    if not f.exists():
        return {}
    runs = [r for r in json.loads(f.read_text(encoding="utf-8")).get("runs", []) if str(r.get("build", "")).strip() == build.strip()]
    return {so: r.get("status", "") for so, r in runs[-1].get("results", {}).items()} if runs else {}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    loi = []
    for t in sys.argv[1:]:
        p = Path(t).resolve()
        loi += kiem_tep(ROOT, p.relative_to(ROOT).as_posix())
    for x in loi:
        print("LỖI  " + x)
    print(f"Kết quả kiểm sự thật: {len(loi)} lỗi")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
