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
READABLE_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
# Hình kiểu đường kẻ: coi như mũi tên/đường nối, không phải hình có chữ.
LINE_SHAPES = {"line", "straightConnector1"} | {f"{k}Connector{n}" for k in ("bent", "curved") for n in range(2, 6)}
TOLERANCE = 250000  # EMU (~0,7 cm): đầu mũi tên cách hình bao nhiêu thì vẫn coi là chạm hình

# Tên hình có sẵn (prstGeom) hay gặp trong flow → tên tiếng Việt cho người đọc.
SHAPE_NAMES = {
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


def real_extension(data, given_ext):
    """Đuôi theo nội dung (Excel Online lưu ảnh đuôi .tmp, có file đuôi .bin)."""
    head = data[:48]
    if head.startswith(b"\x89PNG"):
        return ".png"
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if head.startswith(b"BM"):
        return ".bmp"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    if head[40:44] == b" EMF":
        return ".emf"
    if head.startswith(b"\xd7\xcd\xc6\x9a"):
        return ".wmf"
    return given_ext


def cell_position(ref):
    """'G45' → (44, 6) để xếp ghi chú theo vị trí."""
    m = re.match(r"([A-Z]+)(\d+)", ref or "")
    if not m:
        return (10**9, 10**9)
    column = 0
    for ch in m.group(1):
        column = column * 26 + ord(ch) - 64
    return (int(m.group(2)) - 1, column - 1)


def column_letter(n):
    """0 → A, 25 → Z, 26 → AA."""
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def read_xml(z, name):
    try:
        return ET.fromstring(z.read(name))
    except KeyError:
        return None


def read_rels(z, file_name):
    """Trả {rId: (đích tuyệt đối trong zip, loại)} cho file `ten_file`."""
    folder, name = posixpath.split(file_name)
    root = read_xml(z, posixpath.join(folder, "_rels", name + ".rels"))
    result = {}
    if root is None:
        return result
    for rel in root.findall("pr:Relationship", NS):
        target = rel.get("Target", "")
        if rel.get("TargetMode") == "External":
            result[rel.get("Id")] = (target, rel.get("Type", "").rsplit("/", 1)[-1] + " (ngoài file)")
            continue
        file_path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(folder, target))
        result[rel.get("Id")] = (file_path, rel.get("Type", "").rsplit("/", 1)[-1])
    return result


def shape_text(el):
    """Chữ trong txBody: mỗi đoạn một dòng."""
    if el is None:
        return ""
    lines = []
    for p in el.iter(f"{{{NS['a']}}}p"):
        lines.append("".join(t.text or "" for t in p.iter(f"{{{NS['a']}}}t")))
    return "\n".join(lines).strip()


def anchor_position(anchor):
    """(hàng, cột, chữ mô tả) của góc trên trái; absoluteAnchor không có ô."""
    f = anchor.find("xdr:from", NS)
    if f is None:
        return (10**9, 10**9, "không gắn ô")
    column = int(f.findtext("xdr:col", "0", NS))
    row = int(f.findtext("xdr:row", "0", NS))
    o = f"{column_letter(column)}{row + 1}"
    t = anchor.find("xdr:to", NS)
    if t is not None:
        o2 = f"{column_letter(int(t.findtext('xdr:col', '0', NS)))}{int(t.findtext('xdr:row', '0', NS)) + 1}"
        if o2 != o:
            o = f"{o}:{o2}"
    return (row, column, o)


class Sheet:
    def __init__(self, index, name):
        self.index, self.name = index, name
        self.entries = []          # (hàng, cột, thứ tự, dòng md)
        self.shapes = {}         # id hình → tên hiển thị
        self.bbox = {}          # id hình → (x1, y1, x2, y2) EMU trên sheet, để đoán mũi tên theo vị trí
        self.connectors = []        # mũi tên/đường nối, xử lý sau khi biết hết hình
        self.notes = []      # (ô, người, chữ)
        self.images = {}          # tên file ảnh → các chỗ đặt (một ảnh có thể đặt hàng nghìn ô)


def short_name(text, default):
    text = " ".join(text.split())
    if not text:
        return default
    return text if len(text) <= 60 else text[:57] + "…"


def to_sheet_coords(transforms, x, y):
    """Đổi tọa độ trong nhóm hình về tọa độ sheet. transforms = [(ox, oy, chx, chy, sx, sy), ...] từ trong ra ngoài."""
    for ox, oy, chx, chy, sx, sy in transforms:
        x, y = ox + (x - chx) * sx, oy + (y - chy) * sy
    return x, y


def shape_frame(el, transforms):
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
    angle = math.radians(int(xf.get("rot", "0")) / 60000)  # rot: 1/60000 độ, chiều kim đồng hồ
    cos, sin = math.cos(angle), math.sin(angle)

    def point(dx, dy):  # dx, dy tính từ tâm, trước khi xoay
        return to_sheet_coords(transforms, tx + dx * cos - dy * sin, ty + dx * sin + dy * cos)

    sx = -1 if xf.get("flipH") in ("1", "true") else 1
    sy = -1 if xf.get("flipV") in ("1", "true") else 1
    head, tail = point(-sx * w / 2, -sy * h / 2), point(sx * w / 2, sy * h / 2)
    corners = [point(i * w / 2, j * h / 2) for i in (-1, 1) for j in (-1, 1)]
    bbox = (min(p[0] for p in corners), min(p[1] for p in corners), max(p[0] for p in corners), max(p[1] for p in corners))
    return head, tail, bbox


def group_transform(el, transforms):
    xf = el.find("xdr:grpSpPr/a:xfrm", NS)
    try:
        off, ext = xf.find("a:off", NS), xf.find("a:ext", NS)
        ch_off, ch_ext = xf.find("a:chOff", NS), xf.find("a:chExt", NS)
        sx = int(ext.get("cx")) / max(int(ch_ext.get("cx")), 1)
        sy = int(ext.get("cy")) / max(int(ch_ext.get("cy")), 1)
        return [(int(off.get("x")), int(off.get("y")), int(ch_off.get("x")), int(ch_off.get("y")), sx, sy)] + transforms
    except (AttributeError, TypeError, ValueError):
        return transforms


def record_connector(el, sh, pos, indent, hidden_labels, order, transforms):
    """Mũi tên/đường nối: ghi lại, nối với hình sau khi đã biết hết hình của sheet."""
    st = el.find(".//a:stCxn", NS)
    en = el.find(".//a:endCxn", NS)
    k = shape_frame(el, transforms)
    head = tail = None
    if k:
        head, tail, _ = k
        ln = el.find("xdr:spPr/a:ln", NS)
        has_arrow = lambda name: ln is not None and ln.find(f"a:{name}", NS) is not None and \
            ln.find(f"a:{name}", NS).get("type", "none") != "none"
        if has_arrow("headEnd") and not has_arrow("tailEnd"):
            head, tail = tail, head  # mũi tên vẽ ngược: đầu nhọn ở điểm đầu
    sh.connectors.append({
        "st": st.get("id") if st is not None else None, "en": en.get("id") if en is not None else None,
        "dau": head, "cuoi": tail, "chu": short_name(shape_text(el.find("xdr:txBody", NS)), ""),
        "vt": pos, "lui": indent, "an": hidden_labels, "tt": next(order)})


def nearest_shape(sh, point, skip=None):
    """Hình gần điểm nhất (trong sai số), hoặc None."""
    if point is None:
        return None
    x, y = point
    best, best_dist = None, TOLERANCE
    for hid, (x1, y1, x2, y2) in sh.bbox.items():
        if hid == skip:
            continue
        dx = max(min(x1, x2) - x, 0, x - max(x1, x2))
        dy = max(min(y1, y2) - y, 0, y - max(y1, y2))
        dist = (dx * dx + dy * dy) ** 0.5
        if dist <= best_dist:
            best, best_dist = hid, dist
    return best


def connect_lines(sh):
    """Trả danh sách (tên đầu, tên cuối, chữ, ghi chú); mũi tên không nối được thì thêm dòng vào sh.entries."""
    result = []
    for d in sh.connectors:
        if d["st"] in sh.shapes and d["en"] in sh.shapes:
            result.append((sh.shapes[d["st"]], sh.shapes[d["en"]], d["chu"], ""))
            continue
        a = nearest_shape(sh, d["dau"])
        b = nearest_shape(sh, d["cuoi"], skip=a)
        if a and b:
            reason = "mã hình trong file không khớp" if d["st"] or d["en"] else "mũi tên không gắn vào hình"
            result.append((sh.shapes[a], sh.shapes[b], d["chu"], f" *(đoán theo vị trí hai đầu mũi tên, {reason}: soát lại)*"))
            continue
        row, column, o = d["vt"]
        one_end = sh.shapes.get(a or b) if (a or b) else None
        extra = f", một đầu chạm \"{one_end}\"" if one_end else ""
        sh.entries.append((row, column, d["tt"], f"{d['lui']}- `{o}` **Mũi tên/đường nối không gắn vào hình**{d['an']}"
                       + (f": \"{d['chu']}\"" if d["chu"] else "") + extra
                       + " — xem bản PDF của sheet để biết nối gì với gì"))
    return result


def walk_shape(el, sh, z, rels, images_dir, counts, group, pos, order, warnings, transforms=()):
    """Đi qua một hình (sp, pic, cxnSp, grpSp, graphicFrame); thêm dòng vào sh.entries."""
    transforms = list(transforms)
    tag = el.tag.split("}")[1]
    row, column, o = pos
    indent = "  " * len(group)
    nv_pr = el.find(".//xdr:cNvPr", NS)
    hid = nv_pr.get("id") if nv_pr is not None else None
    orig_name = nv_pr.get("name", "") if nv_pr is not None else ""
    alt_text = (nv_pr.get("descr") or nv_pr.get("title") or "").strip() if nv_pr is not None else ""
    hidden = nv_pr is not None and nv_pr.get("hidden") in ("1", "true")
    hidden_labels = " *(đang ẩn)*" if hidden else ""

    if tag == "grpSp":
        sh.entries.append((row, column, next(order), f"{indent}- `{o}` **Nhóm hình** \"{orig_name}\"{hidden_labels}:"))
        child_transforms = group_transform(el, transforms)
        children = [c for c in el if c.tag.split("}")[1] in ("sp", "pic", "cxnSp", "grpSp", "graphicFrame")]

        def position_key(c):  # trên xuống, trái sang
            k = shape_frame(c, child_transforms)
            return (k[2][1], k[2][0]) if k else (0, 0)
        for child in sorted(children, key=position_key):
            walk_shape(child, sh, z, rels, images_dir, counts, group + [orig_name], pos, order, warnings, child_transforms)
        return

    if tag == "pic":
        blip = el.find(".//a:blip", NS)
        rid = blip.get(R_EMBED) if blip is not None else None
        source, _ = rels.get(rid, (None, None))
        default = re.fullmatch(r"(picture|image|hình ảnh|ảnh|図)\s*\d*", alt_text, flags=re.IGNORECASE)
        desc = alt_text if alt_text and not default else ""
        if source and source in z.namelist():
            image_name = counts["chep"].get(source)
            if image_name is None:  # chép mỗi ảnh một lần, dù đặt ở bao nhiêu ô
                data = z.read(source)
                given_ext = real_extension(data, Path(source).suffix.lower() or ".bin")
                counts["so"] += 1
                sheet_slug = re.sub(r"[^\w\-]+", "-", sh.name, flags=re.UNICODE).strip("-") or "sheet"
                image_name = f"{sh.index:02d}-{sheet_slug}-{counts['so']:02d}{given_ext}"
                (images_dir / image_name).write_bytes(data)
                counts["chep"][source] = image_name
                if given_ext not in READABLE_IMAGE_EXTS:
                    warnings.add(f"Sheet \"{sh.name}\" có ảnh {given_ext}: xuất sheet ra PDF để xem.")
            sh.images.setdefault(image_name, []).append((row, column, o, indent, hidden_labels, desc, next(order)))
        else:
            image_name = None
            warnings.add(f"Sheet \"{sh.name}\" có ảnh không nằm trong file.")
            sh.entries.append((row, column, next(order), f"{indent}- `{o}` **Ảnh**{hidden_labels}: "
                           "ảnh liên kết ra ngoài file hoặc thiếu, không chép được"
                           + (f" — mô tả kèm ảnh: \"{desc}\"" if desc else "")))
        if hid:
            label = desc or orig_name or image_name or ""
            sh.shapes[hid] = f"ảnh \"{label}\"" if label else "ảnh"
            k = shape_frame(el, transforms)
            if k:
                sh.bbox[hid] = k[2]
        return

    geom = el.find(".//a:prstGeom", NS)
    shape_type = geom.get("prst") if geom is not None else ("tự vẽ" if el.find(".//a:custGeom", NS) is not None else "")
    if tag == "cxnSp" or (tag == "sp" and shape_type in LINE_SHAPES):
        record_connector(el, sh, pos, indent, hidden_labels, order, transforms)
        return

    if tag == "graphicFrame":
        chart = el.find(".//c:chart", NS)
        if chart is not None:
            source, _ = rels.get(chart.get(R_ID), (None, None))
            title = ""
            root = read_xml(z, source) if source else None
            if root is not None:
                status = root.find(".//c:title", NS)
                title = shape_text(status) if status is not None else ""
            sh.entries.append((row, column, next(order), f"{indent}- `{o}` **Biểu đồ**{hidden_labels}"
                           + (f" \"{title}\"" if title else "") + " — số liệu nằm ở ô nguồn; muốn xem hình thì xuất PDF"))
            warnings.add(f"Sheet \"{sh.name}\" có biểu đồ: chỉ ghi tiêu đề, xem hình bằng PDF.")
        else:
            sh.entries.append((row, column, next(order), f"{indent}- `{o}` **Khung đối tượng khác** (SmartArt, OLE…) \"{orig_name}\" — xuất PDF để xem"))
            warnings.add(f"Sheet \"{sh.name}\" có SmartArt/đối tượng nhúng: xuất sheet ra PDF để xem.")
        return

    # sp: text box hoặc hình vẽ
    cnv = el.find("xdr:nvSpPr/xdr:cNvSpPr", NS)
    is_textbox = cnv is not None and cnv.get("txBox") in ("1", "true")
    text = shape_text(el.find("xdr:txBody", NS))
    if is_textbox:
        kind = "Text box"
    else:
        kind = f"Hình \"{SHAPE_NAMES.get(shape_type, shape_type or 'không rõ')}\""
    link_note = f" (chữ lấy từ ô {el.get('textlink')})" if el.get("textlink") else ""
    if text:
        if "\n" in text:
            block = "\n".join(f"{indent}  > {d}" if d else f"{indent}  >" for d in text.split("\n"))
            lines = f"{indent}- `{o}` **{kind}**{hidden_labels}{link_note}:\n{block}"
        else:
            lines = f"{indent}- `{o}` **{kind}**{hidden_labels}{link_note}: \"{text}\""
    else:
        lines = f"{indent}- `{o}` **{kind}**{hidden_labels}{link_note} (không có chữ)"
    sh.entries.append((row, column, next(order), lines))
    if hid:
        sh.shapes[hid] = short_name(text, f"{SHAPE_NAMES.get(shape_type, 'hình')} {orig_name}".strip())
        k = shape_frame(el, transforms)
        if k:
            sh.bbox[hid] = k[2]


MAX_REPEATS = 3  # một ảnh đặt quá số chỗ này trên một sheet thì gom thành một dòng


def collect_images(sh):
    """Đưa ảnh vào sh.entries: ảnh đặt ít chỗ thì mỗi chỗ một dòng; đặt nhiều chỗ (biểu tượng trong ô) thì một dòng."""
    placements = 0
    for image_name, places in sh.images.items():
        placements += len(places)
        given_ext = Path(image_name).suffix
        link_note = f"[anh/{image_name}](anh/{image_name})"
        if given_ext not in READABLE_IMAGE_EXTS:
            link_note += f" — định dạng {given_ext} không xem trực tiếp được: xuất sheet này ra PDF để xem"
        in_group = [c for c in places if c[3]]   # ảnh nằm trong nhóm hình: giữ đúng chỗ trong nhóm
        places = [c for c in places if not c[3]]
        for row, column, o, indent, hidden, desc, seq in in_group:
            sh.entries.append((row, column, seq, f"{indent}- `{o}` **Ảnh**{hidden}: {link_note}"
                           + (f" — mô tả kèm ảnh: \"{desc}\"" if desc else "")))
        if not places:
            continue
        if len(places) <= MAX_REPEATS:
            for row, column, o, indent, hidden, desc, seq in places:
                sh.entries.append((row, column, seq, f"{indent}- `{o}` **Ảnh**{hidden}: {link_note}"
                               + (f" — mô tả kèm ảnh: \"{desc}\"" if desc else "")))
            continue
        places = sorted(places)
        h1, c1 = min(c[0] for c in places), min(c[1] for c in places)
        h2, c2 = max(c[0] for c in places), max(c[1] for c in places)
        distinct_cells = list(dict.fromkeys(c[2].split(":")[0] for c in places))
        examples = ", ".join(distinct_cells[:5])
        overlap_note = (f" Chỉ có {len(distinct_cells)} ô khác nhau: ảnh chồng nhiều lớp lên cùng ô (hay gặp khi copy dòng có ảnh), "
                 "không phải mỗi lần là một ý.") if len(distinct_cells) < len(places) else ""
        desc = next((c[5] for c in places if c[5]), "")
        sh.entries.append((places[0][0], places[0][1], places[0][6],
                       f"- `{column_letter(c1)}{h1 + 1}:{column_letter(c2)}{h2 + 1}` **Ảnh lặp lại {len(places)} lần**: {link_note}"
                       + (f" — mô tả kèm ảnh: \"{desc}\"" if desc else "")
                       + f" — cùng một ảnh đặt ở nhiều ô (biểu tượng, ảnh mẫu…), mở ảnh xem một lần là đủ; ví dụ ô {examples}. "
                         "Ảnh này mang ý gì (trạng thái, dữ liệu mẫu…) thì xem chú thích trên sheet hoặc hỏi BA." + overlap_note))
    return len(sh.images), placements


GOOGLE_NOTE_PREFIX = re.compile(r"=+\s*ID#\S+\s+(?:.*?\s+)?\((\d{4}-\d\d-\d\d)[^)]*\)\s*")


def clean_note(text):
    """Ghi chú Google Sheets xuất ra có tiền tố '====== ID#… Tên (ngày giờ)': chỉ giữ ngày."""
    return GOOGLE_NOTE_PREFIX.sub(lambda m: f"[{m.group(1)}] ", text).strip()


def read_notes(z, source, sh):
    root = read_xml(z, source)
    if root is None:
        return
    authors = [a.text or "" for a in root.findall("m:authors/m:author", NS)]
    for c in root.findall("m:commentList/m:comment", NS):
        text = "".join(t.text or "" for t in c.iter(f"{{{NS['m']}}}t")).strip()
        i = int(c.get("authorId", "-1"))
        sh.notes.append((c.get("ref", "?"), authors[i] if 0 <= i < len(authors) else "", clean_note(text)))


def read_threaded_comments(z, source, sh):
    """Threaded comments (Excel 365): chữ nằm ở <text>."""
    root = read_xml(z, source)
    if root is None:
        return
    for c in root:
        if c.tag.endswith("threadedComment"):
            t = next((x for x in c if x.tag.endswith("text")), None)
            sh.notes.append((c.get("ref", "?"), "", (t.text or "").strip() if t is not None else ""))


def split_workbook(file, out_dir):
    images_dir = out_dir / "anh"
    images_dir.mkdir(parents=True, exist_ok=True)
    warnings = set()
    with zipfile.ZipFile(file) as z:
        wb = read_xml(z, "xl/workbook.xml")
        if wb is None:
            raise SystemExit("Không thấy xl/workbook.xml: file không phải .xlsx/.xlsm (file .xls cũ: mở Excel, Lưu thành .xlsx).")
        wb_rels = read_rels(z, "xl/workbook.xml")
        sheets = []
        image_store = {"so": 0, "chep": {}}  # ảnh đã chép, dùng chung cả file
        for so, s in enumerate(wb.findall("m:sheets/m:sheet", NS), 1):
            sh = Sheet(so, s.get("name", f"Sheet{so}"))
            state = s.get("state", "visible")
            source, _ = wb_rels.get(s.get(R_ID), (None, None))
            sheets.append((sh, state))
            if not source:
                continue
            order = iter(range(10**9))
            for rid, (target, kind) in read_rels(z, source).items():
                if kind == "drawing":
                    root = read_xml(z, target)
                    if root is None:
                        continue
                    rels = read_rels(z, target)
                    counts = image_store
                    for anchor in root:
                        pos = anchor_position(anchor)
                        for child in anchor:
                            if child.tag.split("}")[1] in ("sp", "pic", "cxnSp", "grpSp", "graphicFrame"):
                                walk_shape(child, sh, z, rels, images_dir, counts, [], pos, order, warnings)
                elif kind == "comments":
                    read_notes(z, target, sh)
                elif kind == "threadedComment":
                    read_threaded_comments(z, target, sh)
                elif kind == "vmlDrawing":
                    pass  # hộp ghi chú cũ: chữ đã có ở comments
            # Ảnh nền, ảnh trong ô (Excel 365 "Place in cell") không nằm ở drawing: báo để xem PDF.
            ws = read_xml(z, source)
            if ws is not None and ws.find("m:picture", NS) is not None:
                warnings.add(f"Sheet \"{sh.name}\" có ảnh nền: xuất PDF để xem.")
        if any(n.startswith("xl/richData/") for n in z.namelist()):
            warnings.add("File có ảnh đặt trong ô (Place in cell): script chưa tách loại này, xuất PDF để xem.")

    total = {"anh": 0, "cho_anh": 0, "chu": 0, "noi": 0, "ghi_chu": 0}
    lines = [f"# Hình và chữ ngoài ô: {file.name}", "",
            "Tách bằng `scripts/tach-excel.py`. Mỗi mục ghi ô neo (góc trên trái hoặc vùng phủ) để ghép với bảng chữ từ "
            "`doi-sang-markdown.py`. Thứ tự: trên xuống, trái sang, theo vị trí trên sheet. Đây là bản đọc máy: "
            "flow vẽ bằng ảnh thì phải mở ảnh xem; chỗ nào nghi ngờ thì so với file gốc hoặc bản PDF.", ""]
    for sh, state in sheets:
        connections = connect_lines(sh)
        _, placements = collect_images(sh)
        total["cho_anh"] += placements
        if not (sh.entries or connections or sh.notes):
            continue
        hidden = "" if state == "visible" else f" *(sheet {'ẩn' if state == 'hidden' else 'ẩn sâu'})*"
        lines += [f"## Sheet {sh.index}: {sh.name}{hidden}", ""]
        for _, _, _, d in sorted(sh.entries):
            lines.append(d)
        total["chu"] += sum(("**Text box**" in m[3] or "**Hình \"" in m[3]) for m in sh.entries)
        if connections:
            lines += ["", "**Mũi tên nối giữa các hình** (đọc từ đầu mũi tên tới cuối mũi tên):", ""]
            for a, b, text, note in connections:
                label = f" — chữ trên mũi tên: \"{text}\"" if text else ""
                lines.append(f"- {a} → {b}{label}{note}")
            total["noi"] += len(connections)
            if any(g for *_, g in connections):
                warnings.add(f"Sheet \"{sh.name}\" có mũi tên nối đoán theo vị trí: so với bản PDF.")
        if sh.notes:
            lines += ["", "**Ghi chú gắn vào ô:**", ""]
            for o, author, text in sorted(sh.notes, key=lambda x: cell_position(x[0])):
                who = f" ({author})" if author and author.lower() not in ("unknown author", "author", "tác giả") else ""
                lines.append(f"- `{o}`{who}: \"{' '.join(text.split())}\"")
            total["ghi_chu"] += len(sh.notes)
        lines.append("")
    if warnings:
        lines += ["## Cần xem thêm bằng PDF", ""] + [f"- {c}" for c in sorted(warnings)] + [""]
    if not any(v for k, v in total.items() if k != "anh") and not image_store["chep"]:
        lines += ["File không có ảnh, text box, hình vẽ hay ghi chú ô. Chữ trong ô: dùng `doi-sang-markdown.py`.", ""]
    total["anh"] = len(image_store["chep"])
    (out_dir / "hinh-va-chu.md").write_text("\n".join(lines), encoding="utf-8")
    return total, warnings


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
        total, warnings = split_workbook(a.file, a.ra)
    except zipfile.BadZipFile:
        print("File không mở được như .xlsx (hỏng, có mật khẩu, hoặc không phải Excel).", file=sys.stderr)
        return 2
    placed = f" (đặt ở {total['cho_anh']} chỗ)" if total["cho_anh"] > total["anh"] else ""
    print(f"Xong: {total['anh']} ảnh{placed}, {total['chu']} text box/hình có chữ, {total['noi']} mũi tên nối hình, "
          f"{total['ghi_chu']} ghi chú ô. Đọc: {a.ra / 'hinh-va-chu.md'}")
    if warnings:
        print(f"Cần xem thêm bằng PDF: {len(warnings)} mục (cuối file md).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
