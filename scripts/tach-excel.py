#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tách phần MarkItDown bỏ sót trong file Excel requirement: ảnh, text box, hình vẽ flow (kể cả mũi tên nối
giữa các hình), nhóm hình, ghi chú ô (comment/note), biểu đồ. Chỉ dùng thư viện có sẵn của Python, chạy được ở máy nào.

    python -X utf8 scripts/tach-excel.py <file.xlsx|.xlsm> -o <thư-mục-tạm>/<tên>

Ra thư mục `-o`:
  - `hinh-va-chu.md`: từng sheet, mọi thứ xếp theo vị trí trên sheet (trên xuống, trái sang), mỗi thứ ghi ô neo
    (ví dụ `B4`) để ghép với bảng chữ; text box ghi nguyên chữ; flow vẽ bằng hình ghi thành danh sách
    "hình A → hình B" khi mũi tên có gắn vào hình.
  - `anh/`: ảnh chép ra, tên `<số sheet>-<sheet>-<NN>.<đuôi>`; mở bằng công cụ đọc ảnh để xem flow vẽ sẵn.

Chữ trong ô và bảng: vẫn dùng `scripts/doi-sang-markdown.py` (MarkItDown). Hai file ghép lại theo ô neo.
Không đọc `.xls` đời cũ (mở Excel, Lưu thành .xlsx). Ảnh EMF/WMF không mở được bằng công cụ đọc ảnh: xuất sheet
đó ra PDF để xem. Chỉ đưa file đã biết nguồn; script chỉ đọc file, không chạy macro, không ghi gì cạnh file gốc.
"""
import argparse
import math
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
}
R_ID = f"{{{NS['r']}}}id"
R_EMBED = f"{{{NS['r']}}}embed"
DOC_ANH_DUOC = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
# Hình kiểu đường kẻ: coi như mũi tên/đường nối, không phải hình có chữ.
KIEU_DUONG = {"line", "straightConnector1"} | {f"{k}Connector{n}" for k in ("bent", "curved") for n in range(2, 6)}
SAI_SO = 250000  # EMU (~0,7 cm): đầu mũi tên cách hình bao nhiêu thì vẫn coi là chạm hình

# Tên hình có sẵn (prstGeom) hay gặp trong flow → tên tiếng Việt cho người đọc.
TEN_HINH = {
    "flowChartProcess": "bước xử lý",
    "flowChartAlternateProcess": "bước xử lý",
    "flowChartDecision": "điều kiện (rẽ nhánh)",
    "flowChartTerminator": "bắt đầu/kết thúc",
    "flowChartInputOutput": "nhập/xuất dữ liệu",
    "flowChartDocument": "tài liệu",
    "flowChartMultidocument": "nhiều tài liệu",
    "flowChartPredefinedProcess": "xử lý con",
    "flowChartManualInput": "người dùng nhập",
    "flowChartManualOperation": "thao tác tay",
    "flowChartConnector": "điểm nối",
    "flowChartOffpageConnector": "nối sang trang khác",
    "flowChartMagneticDisk": "cơ sở dữ liệu",
    "flowChartPreparation": "chuẩn bị",
    "flowChartDisplay": "hiển thị",
    "flowChartDelay": "chờ",
    "diamond": "hình thoi (thường là điều kiện)",
    "rect": "hình chữ nhật",
    "roundRect": "hình chữ nhật bo góc",
    "ellipse": "hình elip",
    "snip1Rect": "hình chữ nhật cắt góc",
    "snip2SameRect": "hình chữ nhật cắt góc",
    "snipRoundRect": "hình chữ nhật cắt góc",
    "round1Rect": "hình chữ nhật bo góc",
    "round2SameRect": "hình chữ nhật bo góc",
    "can": "hình trụ (thường là cơ sở dữ liệu)",
    "parallelogram": "hình bình hành (thường là nhập/xuất)",
    "hexagon": "hình lục giác (thường là chuẩn bị)",
    "cloud": "đám mây",
    "triangle": "tam giác",
    "plaque": "bảng",
    "wedgeRectCallout": "chú thích",
    "wedgeEllipseCallout": "chú thích",
    "cloudCallout": "chú thích",
    "callout1": "chú thích",
    "borderCallout1": "chú thích",
    "wedgeRoundRectCallout": "chú thích",
    "rightArrow": "mũi tên",
    "leftArrow": "mũi tên",
    "downArrow": "mũi tên",
    "upArrow": "mũi tên",
}


def real_extension(du_lieu, duoi):
    """Đuôi theo nội dung (Excel Online lưu ảnh đuôi .tmp, có file đuôi .bin)."""
    dau = du_lieu[:48]
    if dau.startswith(b"\x89PNG"):
        return ".png"
    if dau.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if dau[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if dau.startswith(b"BM"):
        return ".bmp"
    if dau[:4] == b"RIFF" and dau[8:12] == b"WEBP":
        return ".webp"
    if dau[40:44] == b" EMF":
        return ".emf"
    if dau.startswith(b"\xd7\xcd\xc6\x9a"):
        return ".wmf"
    return duoi


def cell_position(ref):
    """'G45' → (44, 6) để xếp ghi chú theo vị trí."""
    m = re.match(r"([A-Z]+)(\d+)", ref or "")
    if not m:
        return (10**9, 10**9)
    cot = 0
    for ch in m.group(1):
        cot = cot * 26 + ord(ch) - 64
    return (int(m.group(2)) - 1, cot - 1)


def column_letter(n):
    """0 → A, 25 → Z, 26 → AA."""
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def read_xml(z, ten):
    try:
        return ET.fromstring(z.read(ten))
    except KeyError:
        return None


def read_rels(z, ten_file):
    """Trả {rId: (đích tuyệt đối trong zip, loại)} cho file `ten_file`."""
    thu_muc, ten = posixpath.split(ten_file)
    goc = read_xml(z, posixpath.join(thu_muc, "_rels", ten + ".rels"))
    kq = {}
    if goc is None:
        return kq
    for rel in goc.findall("pr:Relationship", NS):
        dich = rel.get("Target", "")
        if rel.get("TargetMode") == "External":
            kq[rel.get("Id")] = (dich, rel.get("Type", "").rsplit("/", 1)[-1] + " (ngoài file)")
            continue
        duong = dich.lstrip("/") if dich.startswith("/") else posixpath.normpath(posixpath.join(thu_muc, dich))
        kq[rel.get("Id")] = (duong, rel.get("Type", "").rsplit("/", 1)[-1])
    return kq


def shape_text(el):
    """Chữ trong txBody: mỗi đoạn một dòng."""
    if el is None:
        return ""
    dong = []
    for p in el.iter(f"{{{NS['a']}}}p"):
        dong.append("".join(t.text or "" for t in p.iter(f"{{{NS['a']}}}t")))
    return "\n".join(dong).strip()


def anchor_position(anchor):
    """(hàng, cột, chữ mô tả) của góc trên trái; absoluteAnchor không có ô."""
    f = anchor.find("xdr:from", NS)
    if f is None:
        return (10**9, 10**9, "không gắn ô")
    cot = int(f.findtext("xdr:col", "0", NS))
    hang = int(f.findtext("xdr:row", "0", NS))
    o = f"{column_letter(cot)}{hang + 1}"
    t = anchor.find("xdr:to", NS)
    if t is not None:
        o2 = f"{column_letter(int(t.findtext('xdr:col', '0', NS)))}{int(t.findtext('xdr:row', '0', NS)) + 1}"
        if o2 != o:
            o = f"{o}:{o2}"
    return (hang, cot, o)


class Sheet:
    def __init__(self, so, ten):
        self.so, self.ten = so, ten
        self.muc = []          # (hàng, cột, thứ tự, dòng md)
        self.hinh = {}         # id hình → tên hiển thị
        self.hop = {}          # id hình → (x1, y1, x2, y2) EMU trên sheet, để đoán mũi tên theo vị trí
        self.duong = []        # mũi tên/đường nối, xử lý sau khi biết hết hình
        self.ghi_chu = []      # (ô, người, chữ)
        self.anh = {}          # tên file ảnh → các chỗ đặt (một ảnh có thể đặt hàng nghìn ô)


def short_name(chu, mac_dinh):
    chu = " ".join(chu.split())
    if not chu:
        return mac_dinh
    return chu if len(chu) <= 60 else chu[:57] + "…"


def to_sheet_coords(bien, x, y):
    """Đổi tọa độ trong nhóm hình về tọa độ sheet. bien = [(ox, oy, chx, chy, sx, sy), ...] từ trong ra ngoài."""
    for ox, oy, chx, chy, sx, sy in bien:
        x, y = ox + (x - chx) * sx, oy + (y - chy) * sy
    return x, y


def shape_frame(el, bien):
    """Vị trí hình trên sheet: (điểm đầu, điểm cuối, hộp bao (x1, y1, x2, y2)), tính cả lật, xoay, nhóm.
    Điểm đầu/cuối là hai đầu đường chéo theo hướng vẽ (dùng cho mũi tên). None nếu file không ghi vị trí."""
    xf = el.find("xdr:spPr/a:xfrm", NS)
    if xf is None:
        xf = el.find("xdr:grpSpPr/a:xfrm", NS)
    off = xf.find("a:off", NS) if xf is not None else None
    ext = xf.find("a:ext", NS) if xf is not None else None
    if off is None or ext is None:
        return None
    x, y = int(off.get("x", 0)), int(off.get("y", 0))
    w, h = int(ext.get("cx", 0)), int(ext.get("cy", 0))
    tx, ty = x + w / 2, y + h / 2
    goc = math.radians(int(xf.get("rot", "0")) / 60000)  # rot: 1/60000 độ, chiều kim đồng hồ
    cos, sin = math.cos(goc), math.sin(goc)

    def point(dx, dy):  # dx, dy tính từ tâm, trước khi xoay
        return to_sheet_coords(bien, tx + dx * cos - dy * sin, ty + dx * sin + dy * cos)

    sx = -1 if xf.get("flipH") in ("1", "true") else 1
    sy = -1 if xf.get("flipV") in ("1", "true") else 1
    dau, cuoi = point(-sx * w / 2, -sy * h / 2), point(sx * w / 2, sy * h / 2)
    goc4 = [point(i * w / 2, j * h / 2) for i in (-1, 1) for j in (-1, 1)]
    hop = (min(p[0] for p in goc4), min(p[1] for p in goc4), max(p[0] for p in goc4), max(p[1] for p in goc4))
    return dau, cuoi, hop


def group_transform(el, bien):
    xf = el.find("xdr:grpSpPr/a:xfrm", NS)
    try:
        off, ext = xf.find("a:off", NS), xf.find("a:ext", NS)
        position_key, che = xf.find("a:chOff", NS), xf.find("a:chExt", NS)
        sx = int(ext.get("cx")) / max(int(che.get("cx")), 1)
        sy = int(ext.get("cy")) / max(int(che.get("cy")), 1)
        return [(int(off.get("x")), int(off.get("y")), int(position_key.get("x")), int(position_key.get("y")), sx, sy)] + bien
    except (AttributeError, TypeError, ValueError):
        return bien


def record_connector(el, sh, vt, lui, nhan_an, thu_tu, bien):
    """Mũi tên/đường nối: ghi lại, nối với hình sau khi đã biết hết hình của sheet."""
    st = el.find(".//a:stCxn", NS)
    en = el.find(".//a:endCxn", NS)
    k = shape_frame(el, bien)
    dau = cuoi = None
    if k:
        dau, cuoi, _ = k
        ln = el.find("xdr:spPr/a:ln", NS)
        co_mui = lambda ten: ln is not None and ln.find(f"a:{ten}", NS) is not None and \
            ln.find(f"a:{ten}", NS).get("type", "none") != "none"
        if co_mui("headEnd") and not co_mui("tailEnd"):
            dau, cuoi = cuoi, dau  # mũi tên vẽ ngược: đầu nhọn ở điểm đầu
    sh.duong.append({
        "st": st.get("id") if st is not None else None, "en": en.get("id") if en is not None else None,
        "dau": dau, "cuoi": cuoi, "chu": short_name(shape_text(el.find("xdr:txBody", NS)), ""),
        "vt": vt, "lui": lui, "an": nhan_an, "tt": next(thu_tu)})


def nearest_shape(sh, point, bo_qua=None):
    """Hình gần điểm nhất (trong sai số), hoặc None."""
    if point is None:
        return None
    x, y = point
    tot, kc_tot = None, SAI_SO
    for hid, (x1, y1, x2, y2) in sh.hop.items():
        if hid == bo_qua:
            continue
        dx = max(min(x1, x2) - x, 0, x - max(x1, x2))
        dy = max(min(y1, y2) - y, 0, y - max(y1, y2))
        kc = (dx * dx + dy * dy) ** 0.5
        if kc <= kc_tot:
            tot, kc_tot = hid, kc
    return tot


def connect_lines(sh):
    """Trả danh sách (tên đầu, tên cuối, chữ, ghi chú); mũi tên không nối được thì thêm dòng vào sh.muc."""
    kq = []
    for d in sh.duong:
        if d["st"] in sh.hinh and d["en"] in sh.hinh:
            kq.append((sh.hinh[d["st"]], sh.hinh[d["en"]], d["chu"], ""))
            continue
        a = nearest_shape(sh, d["dau"])
        b = nearest_shape(sh, d["cuoi"], bo_qua=a)
        if a and b:
            ly_do = "mã hình trong file không khớp" if d["st"] or d["en"] else "mũi tên không gắn vào hình"
            kq.append((sh.hinh[a], sh.hinh[b], d["chu"], f" *(đoán theo vị trí hai đầu mũi tên, {ly_do}: soát lại)*"))
            continue
        hang, cot, o = d["vt"]
        mot = sh.hinh.get(a or b) if (a or b) else None
        them = f", một đầu chạm \"{mot}\"" if mot else ""
        sh.muc.append((hang, cot, d["tt"], f"{d['lui']}- `{o}` **Mũi tên/đường nối không gắn vào hình**{d['an']}"
                       + (f": \"{d['chu']}\"" if d["chu"] else "") + them
                       + " — xem bản PDF của sheet để biết nối gì với gì"))
    return kq


def walk_shape(el, sh, z, rels, ra_anh, dem, nhom, vt, thu_tu, canh_bao, bien=()):
    """Đi qua một hình (sp, pic, cxnSp, grpSp, graphicFrame); thêm dòng vào sh.muc."""
    bien = list(bien)
    tag = el.tag.split("}")[1]
    hang, cot, o = vt
    lui = "  " * len(nhom)
    nv = el.find(".//xdr:cNvPr", NS)
    hid = nv.get("id") if nv is not None else None
    ten_goc = nv.get("name", "") if nv is not None else ""
    mo_ta = (nv.get("descr") or nv.get("title") or "").strip() if nv is not None else ""
    an = nv is not None and nv.get("hidden") in ("1", "true")
    nhan_an = " *(đang ẩn)*" if an else ""

    if tag == "grpSp":
        sh.muc.append((hang, cot, next(thu_tu), f"{lui}- `{o}` **Nhóm hình** \"{ten_goc}\"{nhan_an}:"))
        bien_con = group_transform(el, bien)
        cac_con = [c for c in el if c.tag.split("}")[1] in ("sp", "pic", "cxnSp", "grpSp", "graphicFrame")]

        def position_key(c):  # trên xuống, trái sang
            k = shape_frame(c, bien_con)
            return (k[2][1], k[2][0]) if k else (0, 0)
        for con in sorted(cac_con, key=position_key):
            walk_shape(con, sh, z, rels, ra_anh, dem, nhom + [ten_goc], vt, thu_tu, canh_bao, bien_con)
        return

    if tag == "pic":
        blip = el.find(".//a:blip", NS)
        rid = blip.get(R_EMBED) if blip is not None else None
        nguon, _ = rels.get(rid, (None, None))
        mac_dinh = re.fullmatch(r"(picture|image|hình ảnh|ảnh|図)\s*\d*", mo_ta, flags=re.IGNORECASE)
        mo = mo_ta if mo_ta and not mac_dinh else ""
        if nguon and nguon in z.namelist():
            ten_anh = dem["chep"].get(nguon)
            if ten_anh is None:  # chép mỗi ảnh một lần, dù đặt ở bao nhiêu ô
                du_lieu = z.read(nguon)
                duoi = real_extension(du_lieu, Path(nguon).suffix.lower() or ".bin")
                dem["so"] += 1
                ten_sheet = re.sub(r"[^\w\-]+", "-", sh.ten, flags=re.UNICODE).strip("-") or "sheet"
                ten_anh = f"{sh.so:02d}-{ten_sheet}-{dem['so']:02d}{duoi}"
                (ra_anh / ten_anh).write_bytes(du_lieu)
                dem["chep"][nguon] = ten_anh
                if duoi not in DOC_ANH_DUOC:
                    canh_bao.add(f"Sheet \"{sh.ten}\" có ảnh {duoi}: xuất sheet ra PDF để xem.")
            sh.anh.setdefault(ten_anh, []).append((hang, cot, o, lui, nhan_an, mo, next(thu_tu)))
        else:
            ten_anh = None
            canh_bao.add(f"Sheet \"{sh.ten}\" có ảnh không nằm trong file.")
            sh.muc.append((hang, cot, next(thu_tu), f"{lui}- `{o}` **Ảnh**{nhan_an}: "
                           "ảnh liên kết ra ngoài file hoặc thiếu, không chép được"
                           + (f" — mô tả kèm ảnh: \"{mo}\"" if mo else "")))
        if hid:
            nhan = mo or ten_goc or ten_anh or ""
            sh.hinh[hid] = f"ảnh \"{nhan}\"" if nhan else "ảnh"
            k = shape_frame(el, bien)
            if k:
                sh.hop[hid] = k[2]
        return

    geom = el.find(".//a:prstGeom", NS)
    kieu = geom.get("prst") if geom is not None else ("tự vẽ" if el.find(".//a:custGeom", NS) is not None else "")
    if tag == "cxnSp" or (tag == "sp" and kieu in KIEU_DUONG):
        record_connector(el, sh, vt, lui, nhan_an, thu_tu, bien)
        return

    if tag == "graphicFrame":
        chart = el.find(".//c:chart", NS)
        if chart is not None:
            nguon, _ = rels.get(chart.get(R_ID), (None, None))
            tieu_de = ""
            goc = read_xml(z, nguon) if nguon else None
            if goc is not None:
                tt = goc.find(".//c:title", NS)
                tieu_de = shape_text(tt) if tt is not None else ""
            sh.muc.append((hang, cot, next(thu_tu), f"{lui}- `{o}` **Biểu đồ**{nhan_an}"
                           + (f" \"{tieu_de}\"" if tieu_de else "") + " — số liệu nằm ở ô nguồn; muốn xem hình thì xuất PDF"))
            canh_bao.add(f"Sheet \"{sh.ten}\" có biểu đồ: chỉ ghi tiêu đề, xem hình bằng PDF.")
        else:
            sh.muc.append((hang, cot, next(thu_tu), f"{lui}- `{o}` **Khung đối tượng khác** (SmartArt, OLE…) \"{ten_goc}\" — xuất PDF để xem"))
            canh_bao.add(f"Sheet \"{sh.ten}\" có SmartArt/đối tượng nhúng: xuất sheet ra PDF để xem.")
        return

    # sp: text box hoặc hình vẽ
    cnv = el.find("xdr:nvSpPr/xdr:cNvSpPr", NS)
    la_textbox = cnv is not None and cnv.get("txBox") in ("1", "true")
    chu = shape_text(el.find("xdr:txBody", NS))
    if la_textbox:
        loai = "Text box"
    else:
        loai = f"Hình \"{TEN_HINH.get(kieu, kieu or 'không rõ')}\""
    lien_ket = f" (chữ lấy từ ô {el.get('textlink')})" if el.get("textlink") else ""
    if chu:
        if "\n" in chu:
            khoi = "\n".join(f"{lui}  > {d}" if d else f"{lui}  >" for d in chu.split("\n"))
            dong = f"{lui}- `{o}` **{loai}**{nhan_an}{lien_ket}:\n{khoi}"
        else:
            dong = f"{lui}- `{o}` **{loai}**{nhan_an}{lien_ket}: \"{chu}\""
    else:
        dong = f"{lui}- `{o}` **{loai}**{nhan_an}{lien_ket} (không có chữ)"
    sh.muc.append((hang, cot, next(thu_tu), dong))
    if hid:
        sh.hinh[hid] = short_name(chu, f"{TEN_HINH.get(kieu, 'hình')} {ten_goc}".strip())
        k = shape_frame(el, bien)
        if k:
            sh.hop[hid] = k[2]


LAP_TOI_DA = 3  # một ảnh đặt quá số chỗ này trên một sheet thì gom thành một dòng


def collect_images(sh):
    """Đưa ảnh vào sh.muc: ảnh đặt ít chỗ thì mỗi chỗ một dòng; đặt nhiều chỗ (biểu tượng trong ô) thì một dòng."""
    so_cho = 0
    for ten_anh, position_key in sh.anh.items():
        so_cho += len(position_key)
        duoi = Path(ten_anh).suffix
        lien_ket = f"[anh/{ten_anh}](anh/{ten_anh})"
        if duoi not in DOC_ANH_DUOC:
            lien_ket += f" — định dạng {duoi} không xem trực tiếp được: xuất sheet này ra PDF để xem"
        trong_nhom = [c for c in position_key if c[3]]   # ảnh nằm trong nhóm hình: giữ đúng chỗ trong nhóm
        position_key = [c for c in position_key if not c[3]]
        for hang, cot, o, lui, an, mo, tt in trong_nhom:
            sh.muc.append((hang, cot, tt, f"{lui}- `{o}` **Ảnh**{an}: {lien_ket}"
                           + (f" — mô tả kèm ảnh: \"{mo}\"" if mo else "")))
        if not position_key:
            continue
        if len(position_key) <= LAP_TOI_DA:
            for hang, cot, o, lui, an, mo, tt in position_key:
                sh.muc.append((hang, cot, tt, f"{lui}- `{o}` **Ảnh**{an}: {lien_ket}"
                               + (f" — mô tả kèm ảnh: \"{mo}\"" if mo else "")))
            continue
        position_key = sorted(position_key)
        h1, c1 = min(c[0] for c in position_key), min(c[1] for c in position_key)
        h2, c2 = max(c[0] for c in position_key), max(c[1] for c in position_key)
        o_rieng = list(dict.fromkeys(c[2].split(":")[0] for c in position_key))
        vi_du = ", ".join(o_rieng[:5])
        chong = (f" Chỉ có {len(o_rieng)} ô khác nhau: ảnh chồng nhiều lớp lên cùng ô (hay gặp khi copy dòng có ảnh), "
                 "không phải mỗi lần là một ý.") if len(o_rieng) < len(position_key) else ""
        mo = next((c[5] for c in position_key if c[5]), "")
        sh.muc.append((position_key[0][0], position_key[0][1], position_key[0][6],
                       f"- `{column_letter(c1)}{h1 + 1}:{column_letter(c2)}{h2 + 1}` **Ảnh lặp lại {len(position_key)} lần**: {lien_ket}"
                       + (f" — mô tả kèm ảnh: \"{mo}\"" if mo else "")
                       + f" — cùng một ảnh đặt ở nhiều ô (biểu tượng, ảnh mẫu…), mở ảnh xem một lần là đủ; ví dụ ô {vi_du}. "
                         "Ảnh này mang ý gì (trạng thái, dữ liệu mẫu…) thì xem chú thích trên sheet hoặc hỏi BA." + chong))
    return len(sh.anh), so_cho


GOOGLE_GHI_CHU = re.compile(r"=+\s*ID#\S+\s+(?:.*?\s+)?\((\d{4}-\d\d-\d\d)[^)]*\)\s*")


def clean_note(chu):
    """Ghi chú Google Sheets xuất ra có tiền tố '====== ID#… Tên (ngày giờ)': chỉ giữ ngày."""
    return GOOGLE_GHI_CHU.sub(lambda m: f"[{m.group(1)}] ", chu).strip()


def read_notes(z, nguon, sh):
    goc = read_xml(z, nguon)
    if goc is None:
        return
    tac_gia = [a.text or "" for a in goc.findall("m:authors/m:author", NS)]
    for c in goc.findall("m:commentList/m:comment", NS):
        chu = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t")).strip()
        i = int(c.get("authorId", "-1"))
        sh.ghi_chu.append((c.get("ref", "?"), tac_gia[i] if 0 <= i < len(tac_gia) else "", clean_note(chu)))


def read_threaded_comments(z, nguon, sh):
    """Threaded comments (Excel 365): chữ nằm ở <text>."""
    goc = read_xml(z, nguon)
    if goc is None:
        return
    for c in goc:
        if c.tag.endswith("threadedComment"):
            t = next((x for x in c if x.tag.endswith("text")), None)
            sh.ghi_chu.append((c.get("ref", "?"), "", (t.text or "").strip() if t is not None else ""))


def split_workbook(file, ra):
    ra_anh = ra / "anh"
    ra_anh.mkdir(parents=True, exist_ok=True)
    canh_bao = set()
    with zipfile.ZipFile(file) as z:
        wb = read_xml(z, "xl/workbook.xml")
        if wb is None:
            raise SystemExit("Không thấy xl/workbook.xml: file không phải .xlsx/.xlsm (file .xls cũ: mở Excel, Lưu thành .xlsx).")
        wb_rels = read_rels(z, "xl/workbook.xml")
        cac_sheet = []
        kho_anh = {"so": 0, "chep": {}}  # ảnh đã chép, dùng chung cả file
        for so, s in enumerate(wb.findall("m:sheets/m:sheet", NS), 1):
            sh = Sheet(so, s.get("name", f"Sheet{so}"))
            trang_thai = s.get("state", "visible")
            nguon, _ = wb_rels.get(s.get(R_ID), (None, None))
            cac_sheet.append((sh, trang_thai))
            if not nguon:
                continue
            thu_tu = iter(range(10**9))
            for rid, (dich, loai) in read_rels(z, nguon).items():
                if loai == "drawing":
                    goc = read_xml(z, dich)
                    if goc is None:
                        continue
                    rels = read_rels(z, dich)
                    dem = kho_anh
                    for anchor in goc:
                        vt = anchor_position(anchor)
                        for con in anchor:
                            if con.tag.split("}")[1] in ("sp", "pic", "cxnSp", "grpSp", "graphicFrame"):
                                walk_shape(con, sh, z, rels, ra_anh, dem, [], vt, thu_tu, canh_bao)
                elif loai == "comments":
                    read_notes(z, dich, sh)
                elif loai == "threadedComment":
                    read_threaded_comments(z, dich, sh)
                elif loai == "vmlDrawing":
                    pass  # hộp ghi chú cũ: chữ đã có ở comments
            # Ảnh nền, ảnh trong ô (Excel 365 "Place in cell") không nằm ở drawing: báo để xem PDF.
            ws = read_xml(z, nguon)
            if ws is not None and ws.find("m:picture", NS) is not None:
                canh_bao.add(f"Sheet \"{sh.ten}\" có ảnh nền: xuất PDF để xem.")
        if any(n.startswith("xl/richData/") for n in z.namelist()):
            canh_bao.add("File có ảnh đặt trong ô (Place in cell): script chưa tách loại này, xuất PDF để xem.")

    tong = {"anh": 0, "cho_anh": 0, "chu": 0, "noi": 0, "ghi_chu": 0}
    dong = [f"# Hình và chữ ngoài ô: {file.name}", "",
            "Tách bằng `scripts/tach-excel.py`. Mỗi mục ghi ô neo (góc trên trái hoặc vùng phủ) để ghép với bảng chữ từ "
            "`doi-sang-markdown.py`. Thứ tự: trên xuống, trái sang, theo vị trí trên sheet. Đây là bản đọc máy: "
            "flow vẽ bằng ảnh thì phải mở ảnh xem; chỗ nào nghi ngờ thì so với file gốc hoặc bản PDF.", ""]
    for sh, trang_thai in cac_sheet:
        noi = connect_lines(sh)
        _, so_cho = collect_images(sh)
        tong["cho_anh"] += so_cho
        if not (sh.muc or noi or sh.ghi_chu):
            continue
        an = "" if trang_thai == "visible" else f" *(sheet {'ẩn' if trang_thai == 'hidden' else 'ẩn sâu'})*"
        dong += [f"## Sheet {sh.so}: {sh.ten}{an}", ""]
        for _, _, _, d in sorted(sh.muc):
            dong.append(d)
        tong["chu"] += sum(("**Text box**" in m[3] or "**Hình \"" in m[3]) for m in sh.muc)
        if noi:
            dong += ["", "**Mũi tên nối giữa các hình** (đọc từ đầu mũi tên tới cuối mũi tên):", ""]
            for a, b, chu, ghi in noi:
                nhan = f" — chữ trên mũi tên: \"{chu}\"" if chu else ""
                dong.append(f"- {a} → {b}{nhan}{ghi}")
            tong["noi"] += len(noi)
            if any(g for *_, g in noi):
                canh_bao.add(f"Sheet \"{sh.ten}\" có mũi tên nối đoán theo vị trí: so với bản PDF.")
        if sh.ghi_chu:
            dong += ["", "**Ghi chú gắn vào ô:**", ""]
            for o, ai, chu in sorted(sh.ghi_chu, key=lambda x: cell_position(x[0])):
                nguoi = f" ({ai})" if ai and ai.lower() not in ("unknown author", "author", "tác giả") else ""
                dong.append(f"- `{o}`{nguoi}: \"{' '.join(chu.split())}\"")
            tong["ghi_chu"] += len(sh.ghi_chu)
        dong.append("")
    if canh_bao:
        dong += ["## Cần xem thêm bằng PDF", ""] + [f"- {c}" for c in sorted(canh_bao)] + [""]
    if not any(v for k, v in tong.items() if k != "anh") and not kho_anh["chep"]:
        dong += ["File không có ảnh, text box, hình vẽ hay ghi chú ô. Chữ trong ô: dùng `doi-sang-markdown.py`.", ""]
    tong["anh"] = len(kho_anh["chep"])
    (ra / "hinh-va-chu.md").write_text("\n".join(dong), encoding="utf-8")
    return tong, canh_bao


def main():
    ap = argparse.ArgumentParser(description="Tách ảnh, text box, hình flow, ghi chú ô từ file Excel requirement.")
    ap.add_argument("file", type=Path, help="file .xlsx hoặc .xlsm")
    ap.add_argument("-o", "--ra", type=Path, required=True, help="thư mục ra (thư mục tạm, không đặt cạnh file gốc)")
    a = ap.parse_args()
    if not a.file.exists():
        print(f"Không thấy file: {a.file}", file=sys.stderr)
        return 2
    if a.file.suffix.lower() == ".xls":
        print("File .xls đời cũ: mở bằng Excel, Lưu thành .xlsx rồi chạy lại.", file=sys.stderr)
        return 2
    try:
        tong, canh_bao = split_workbook(a.file, a.ra)
    except zipfile.BadZipFile:
        print("File không mở được như .xlsx (hỏng, có mật khẩu, hoặc không phải Excel).", file=sys.stderr)
        return 2
    dat = f" (đặt ở {tong['cho_anh']} chỗ)" if tong["cho_anh"] > tong["anh"] else ""
    print(f"Xong: {tong['anh']} ảnh{dat}, {tong['chu']} text box/hình có chữ, {tong['noi']} mũi tên nối hình, "
          f"{tong['ghi_chu']} ghi chú ô. Đọc: {a.ra / 'hinh-va-chu.md'}")
    if canh_bao:
        print(f"Cần xem thêm bằng PDF: {len(canh_bao)} mục (cuối file md).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
