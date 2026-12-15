#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiểm nhanh scripts/tach-excel.py bằng một file Excel GIẢ dựng tại chỗ (flow đăng nhập tự viết, không phải
requirement thật): ảnh PNG, ảnh EMF, text box nhiều dòng, hình flow (bắt đầu, điều kiện, bước xử lý), mũi tên gắn
vào hình có chữ, mũi tên không gắn hình, nhóm hình, ghi chú ô, sheet ẩn. Không cần Excel, không cần cài thêm gói.

    python -X utf8 scripts/selftest/test_tach_excel.py     # mong đợi: RESULT: ALL OK
"""
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "tach-excel.py"
FAILED = []


def check(name, cond):
    print(f"  [{'OK' if cond else 'FAIL'}] {name}")
    if not cond:
        FAILED.append(name)


def png_1x1():
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x80\x00")) + chunk(b"IEND", b""))


X = ('xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
     'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
     'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def anchor(c1, r1, c2, r2, body):
    return (f'<xdr:twoCellAnchor><xdr:from><xdr:col>{c1}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{r1}</xdr:row>'
            f'<xdr:rowOff>0</xdr:rowOff></xdr:from><xdr:to><xdr:col>{c2}</xdr:col><xdr:colOff>0</xdr:colOff>'
            f'<xdr:row>{r2}</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>{body}<xdr:clientData/></xdr:twoCellAnchor>')


def sp(i, shape_name, prst, texts, txbox=False):
    tx = '<xdr:cNvSpPr txBox="1"/>' if txbox else "<xdr:cNvSpPr/>"
    paragraphs = "".join(f"<a:p><a:r><a:t>{d}</a:t></a:r></a:p>" for d in texts)
    return (f'<xdr:sp><xdr:nvSpPr><xdr:cNvPr id="{i}" name="{shape_name}"/>{tx}</xdr:nvSpPr>'
            f'<xdr:spPr><a:prstGeom prst="{prst}"/></xdr:spPr><xdr:txBody><a:bodyPr/>{paragraphs}</xdr:txBody></xdr:sp>')


def connector(i, st, en, texts=""):
    connection = (f'<a:stCxn id="{st}" idx="0"/><a:endCxn id="{en}" idx="0"/>') if st else ""
    tx = f"<xdr:txBody><a:bodyPr/><a:p><a:r><a:t>{texts}</a:t></a:r></a:p></xdr:txBody>" if texts else ""
    return (f'<xdr:cxnSp><xdr:nvCxnSpPr><xdr:cNvPr id="{i}" name="Mui ten {i}"/><xdr:cNvCxnSpPr>{connection}'
            f'</xdr:cNvCxnSpPr></xdr:nvCxnSpPr><xdr:spPr><a:prstGeom prst="straightConnector1"/></xdr:spPr>{tx}</xdr:cxnSp>')


def pic(i, rid, description):
    return (f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{i}" name="Anh {i}" descr="{description}"/><xdr:cNvPicPr/></xdr:nvPicPr>'
            f'<xdr:blipFill><a:blip r:embed="{rid}"/></xdr:blipFill><xdr:spPr/></xdr:pic>')


def build_file(path_in_zip):
    drawing = (f'<?xml version="1.0" encoding="UTF-8"?><xdr:wsDr {X}>'
               + anchor(1, 1, 5, 4, sp(2, "TextBox 1", "rect", ["Ghi chú màn hình:", "Ô Mật khẩu luôn che ký tự."], txbox=True))
               + anchor(1, 6, 3, 8, sp(3, "Bat dau", "flowChartTerminator", ["Mở trang Đăng nhập"]))
               + anchor(1, 10, 3, 13, sp(4, "Dieu kien", "flowChartDecision", ["Tên và mật khẩu đúng?"]))
               + anchor(5, 10, 7, 12, sp(5, "Xu ly", "flowChartProcess", ["Vào trang chủ"]))
               + anchor(1, 15, 3, 17, sp(6, "Bao loi", "flowChartProcess", ["Báo sai tên hoặc mật khẩu"]))
               + anchor(1, 8, 1, 10, connector(7, "3", "4"))
               + anchor(3, 11, 5, 11, connector(8, "4", "5", "Đúng"))
               + anchor(1, 13, 1, 15, connector(9, "4", "6", "Sai"))
               + anchor(8, 1, 9, 3, connector(10, None, None))
               + anchor(8, 6, 12, 14, pic(11, "rId1", "Ảnh chụp màn hình Đăng nhập"))
               + anchor(8, 15, 12, 20, pic(12, "rId2", ""))
               # Ảnh mẫu lặp lại ở cột N (5 chỗ, 2 lần chồng lên N30) và ảnh Excel Online lưu đuôi .tmp
               + "".join(anchor(13, r, 14, r + 1, pic(20 + i, "rId3", "icon_3.jpg"))
                         for i, r in enumerate((29, 29, 31, 33, 35)))
               + anchor(13, 40, 18, 50, pic(30, "rId4", ""))
               + anchor(5, 15, 7, 18, '<xdr:grpSp><xdr:nvGrpSpPr><xdr:cNvPr id="13" name="Nhom 1"/><xdr:cNvGrpSpPr/>'
                        '</xdr:nvGrpSpPr><xdr:grpSpPr/>' + sp(14, "Trong nhom", "wedgeRectCallout", ["Khóa sau [N] lần sai"])
                        + "</xdr:grpSp>")
               + "</xdr:wsDr>")
    files = {
        "[Content_Types].xml": '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        "xl/workbook.xml": ('<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                            f'xmlns:r="{REL}"><sheets><sheet name="Đăng nhập" sheetId="1" r:id="rId1"/>'
                            '<sheet name="Trống" sheetId="2" r:id="rId2"/>'
                            '<sheet name="Nháp" sheetId="3" state="hidden" r:id="rId3"/></sheets></workbook>'),
        "xl/_rels/workbook.xml.rels": ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                       f'<Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/>'
                                       f'<Relationship Id="rId2" Type="{REL}/worksheet" Target="worksheets/sheet2.xml"/>'
                                       f'<Relationship Id="rId3" Type="{REL}/worksheet" Target="/xl/worksheets/sheet3.xml"/>'
                                       "</Relationships>"),
        "xl/worksheets/sheet1.xml": '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
        "xl/worksheets/sheet2.xml": '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
        "xl/worksheets/sheet3.xml": '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
        "xl/worksheets/_rels/sheet1.xml.rels": ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                f'<Relationship Id="rId1" Type="{REL}/drawing" Target="../drawings/drawing1.xml"/>'
                                                f'<Relationship Id="rId2" Type="{REL}/comments" Target="../comments1.xml"/>'
                                                "</Relationships>"),
        "xl/worksheets/_rels/sheet3.xml.rels": ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                f'<Relationship Id="rId1" Type="{REL}/drawing" Target="../drawings/drawing2.xml"/>'
                                                "</Relationships>"),
        "xl/drawings/drawing1.xml": drawing,
        "xl/drawings/drawing2.xml": (f'<?xml version="1.0"?><xdr:wsDr {X}>'
                                     + anchor(0, 0, 2, 2, sp(2, "Nhap", "rect", ["Bản nháp cũ"], txbox=True)) + "</xdr:wsDr>"),
        "xl/drawings/_rels/drawing1.xml.rels": ('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                                                f'<Relationship Id="rId1" Type="{REL}/image" Target="../media/image1.png"/>'
                                                f'<Relationship Id="rId2" Type="{REL}/image" Target="../media/image2.emf"/>'
                                                f'<Relationship Id="rId3" Type="{REL}/image" Target="../media/image3.png"/>'
                                                f'<Relationship Id="rId4" Type="{REL}/image" Target="../media/image4.tmp"/>'
                                                "</Relationships>"),
        "xl/comments1.xml": ('<?xml version="1.0"?><comments xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                             "<authors><author>BA</author></authors><commentList>"
                             '<comment ref="C20" authorId="0"><text><r><t>Số lần sai: chờ BA chốt</t></r></text></comment>'
                             "</commentList></comments>"),
    }
    with zipfile.ZipFile(path_in_zip, "w") as z:
        for shape_name, content in files.items():
            z.writestr(shape_name, content)
        z.writestr("xl/media/image1.png", png_1x1())
        z.writestr("xl/media/image2.emf", b"\x01\x00\x00\x00 gia lap emf")
        z.writestr("xl/media/image3.png", png_1x1())
        z.writestr("xl/media/image4.tmp", png_1x1() + b"khac")  # vẫn là PNG, Excel Online lưu đuôi .tmp


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        xlsx = tmp / "requirement-gia.xlsx"
        build_file(xlsx)
        out_dir = tmp / "ra"
        r = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(xlsx), "-o", str(out_dir)],
                           capture_output=True, text=True, encoding="utf-8")
        check("chạy xong, mã thoát 0", r.returncode == 0)
        md = (out_dir / "hinh-va-chu.md").read_text(encoding="utf-8") if (out_dir / "hinh-va-chu.md").exists() else ""
        images = sorted(p.name for p in (out_dir / "anh").glob("*")) if (out_dir / "anh").exists() else []
        check("dòng tổng kết đếm đúng: 4 ảnh đặt ở 8 chỗ, 3 mũi tên nối hình, 1 ghi chú",
              "4 ảnh (đặt ở 8 chỗ)" in r.stdout and "3 mũi tên nối hình" in r.stdout and "1 ghi chú ô" in r.stdout)
        check("ảnh lặp lại chép một file, gom một dòng có vùng ô",
              len(images) == 4 and "`N30:N36` **Ảnh lặp lại 5 lần**" in md)
        check("ảnh lặp báo chồng lớp (4 ô khác nhau)", "Chỉ có 4 ô khác nhau: ảnh chồng nhiều lớp" in md)
        check("ảnh lặp không đoán là dấu tick", "dấu tick" not in md)
        check("ảnh đuôi .tmp đổi đúng sang .png, không bắt xuất PDF",
              sum(a.endswith(".png") for a in images) == 3 and ".tmp" not in md)
        check("text box giữ đủ hai dòng chữ",
              "**Text box**" in md and "> Ghi chú màn hình:" in md and "> Ô Mật khẩu luôn che ký tự." in md)
        check("text box ghi ô neo B2:F5", "`B2:F5` **Text box**" in md)
        check("hình flow có tên loại hình", "**Hình \"điều kiện (rẽ nhánh)\"**: \"Tên và mật khẩu đúng?\"" in md)
        check("mũi tên nối hình ghi đủ đầu, cuối", "- Mở trang Đăng nhập → Tên và mật khẩu đúng?" in md)
        check("mũi tên giữ chữ nhánh Đúng/Sai",
              "Tên và mật khẩu đúng? → Vào trang chủ — chữ trên mũi tên: \"Đúng\"" in md
              and "→ Báo sai tên hoặc mật khẩu — chữ trên mũi tên: \"Sai\"" in md)
        check("mũi tên không gắn hình được báo riêng", "Mũi tên/đường nối không gắn vào hình" in md)
        check("ảnh được chép ra và link đúng", "01-Đăng-nhập-01.png" in images and "(anh/01-Đăng-nhập-01.png)" in md)
        check("ảnh giữ mô tả kèm ảnh", "mô tả kèm ảnh: \"Ảnh chụp màn hình Đăng nhập\"" in md)
        check("ảnh EMF bị báo phải xem bằng PDF", "định dạng .emf không xem trực tiếp được" in md and "## Cần xem thêm bằng PDF" in md)
        check("hình trong nhóm được đọc", "**Nhóm hình** \"Nhom 1\"" in md and "Khóa sau [N] lần sai" in md)
        check("ghi chú ô có ô và người ghi", "- `C20` (BA): \"Số lần sai: chờ BA chốt\"" in md)
        check("sheet ẩn được đọc và gắn nhãn ẩn", "## Sheet 3: Nháp *(sheet ẩn)*" in md and "Bản nháp cũ" in md)
        check("sheet trống không in mục", "Sheet 2: Trống" not in md)
        positions = [md.find(s) for s in ("Ghi chú màn hình", "Mở trang Đăng nhập\"", "Tên và mật khẩu đúng?\"", "Báo sai tên hoặc mật khẩu\"")]
        check("xếp theo vị trí trên sheet (trên xuống)", all(x >= 0 for x in positions) and positions == sorted(positions))
        broken_xlsx = tmp / "hong.xlsx"
        broken_xlsx.write_bytes(b"khong phai zip")
        r2 = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(broken_xlsx), "-o", str(tmp / "ra2")],
                            capture_output=True, text=True, encoding="utf-8")
        check("file hỏng báo lỗi dễ hiểu, mã thoát 2", r2.returncode == 2 and "không mở được" in r2.stderr)
        if FAILED:
            print(r.stdout, r.stderr)
            print(md)

        # File do LibreOffice vẽ thật (mau/requirement-libreoffice.xlsx, 2026-12-04): mũi tên dọc lưu bằng xoay
        # 90°/270°, mã hình ở stCxn/endCxn bị LibreOffice ghi lệch (7, 8… trong khi hình là 1–5), một đường kẻ tay
        # không chạm hình. Mở lại file bằng LibreOffice thấy mũi tên đầu chỉ ngược lên (Nhập → Mở trang): file thật
        # ghi vậy, script phải đọc đúng như file, không theo ý người vẽ.
        print("File LibreOffice vẽ:")
        out_dir3 = tmp / "ra3"
        r3 = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(HERE / "mau" / "requirement-libreoffice.xlsx"),
                             "-o", str(out_dir3)], capture_output=True, text=True, encoding="utf-8")
        md3 = (out_dir3 / "hinh-va-chu.md").read_text(encoding="utf-8") if (out_dir3 / "hinh-va-chu.md").exists() else ""
        check("chạy xong, đếm 4 mũi tên nối hình", r3.returncode == 0 and "4 mũi tên nối hình" in r3.stdout)
        for a, b in (("Nhập tên và mật khẩu", "Mở trang Đăng nhập"), ("Nhập tên và mật khẩu", "Đúng tên và mật khẩu?"),
                     ("Đúng tên và mật khẩu?", "Vào Trang chủ"), ("Đúng tên và mật khẩu?", "Báo lỗi R3, đếm số lần sai")):
            check(f"nối {a} → {b} (đoán theo vị trí, có nhãn soát lại)", f"- {a} → {b} *(đoán theo vị trí" in md3)
        check("đường kẻ tay không chạm hình được báo riêng", "`H4:J4` **Mũi tên/đường nối không gắn vào hình**" in md3)
        check("text box ba dòng đủ chữ", "> Nút Đăng nhập mờ khi chưa nhập đủ hai ô." in md3)
        check("ghi chú ô không in tên mặc định Unknown Author",
              "- `C5`: \"BA: số lần sai cho phép là [N], chờ chốt.\"" in md3)
        check("ảnh ở sheet 2 chép ra kèm mô tả", "mô tả kèm ảnh: \"Flow vẽ sẵn trong ảnh\"" in md3
              and (out_dir3 / "anh" / "02-Flow-ảnh-01.png").exists())
        check("mục PDF nhắc soát mũi tên đoán", "có mũi tên nối đoán theo vị trí" in md3)
        if FAILED:
            print(md3)
    print("RESULT:", "ALL OK" if not FAILED else f"{len(FAILED)} FAIL")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
