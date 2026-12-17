#!/usr/bin/env python3
"""Bài tự kiểm bộ kiểm sơ đồ khám phá (scripts/kiem-bang-chung-srs.py): sơ đồ đúng thì 0 lỗi, mỗi kiểu sai phải bị bắt.

Dựng một tính năng giả trong thư mục tạm: 3 ảnh "chụp bằng máy" (tệp .chup.json có sha256 khớp ảnh) và các sơ đồ JSON.
Không mở trình duyệt, không cần mạng. Chạy: python -X utf8 scripts/selftest/test_so_do.py → in RESULT: ALL OK khi đạt.
"""
import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import struct
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("kbc", ROOT / "scripts" / "kiem-bang-chung-srs.py")
kbc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kbc)

FAILS = []


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def real_png(w=40, h=30):
    """A valid PNG in pure Python (no Pillow needed to create it), so build-embed can really embed it."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xf0\xe8\xd8" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def shot(folder, name, screen, steps, responses=(), boxes=(), real=False):
    img = folder / name
    img.write_bytes(real_png() if real else b"\x89PNG fake " + name.encode())
    data = {"anh": name, "sha256_anh": hashlib.sha256(img.read_bytes()).hexdigest(), "chu_hien": screen,
            "cac_buoc_truoc_do": list(steps), "phan_hoi": list(responses), "yeu_cau_gui": [], "vi_tri": list(boxes)}
    (folder / (name + ".chup.json")).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


GOOD = {
    "loai": "trang-thai",
    "trang-thai": [
        {"id": "form", "ten": "Sign in to your workspace", "kieu": "xam", "cot": 0, "hang": 0, "anh": ["01"]},
        {"id": "loi", "ten": "Email or password is incorrect.", "kieu": "loi", "cot": 1, "hang": 0, "anh": ["02"]},
        {"id": "shop", "ten": "WELCOME, SUNNY", "kieu": "ok", "cot": 1, "hang": 1, "anh": ["03"]},
    ],
    "chuyen": [
        {"so": 1, "tu": "form", "den": "loi", "nhan": "máy chủ từ chối (401)", "anh": ["02"]},
        {"so": 2, "tu": "form", "den": "shop", "nhan": "máy chủ đồng ý (200)", "anh": ["03"]},
    ],
}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tmp = Path(tempfile.mkdtemp(prefix="test-so-do-"))
    try:
        feat = tmp / "evidence" / "demo" / "features" / "dang-nhap"
        shots = feat / "screenshots"
        shots.mkdir(parents=True)
        (feat / "_src" / "so-do").mkdir(parents=True)
        shot(shots, "01-form.png", "Sign in to your workspace\nSign in", ["mở '/'"])
        shot(shots, "02-sai.png", "Sign in to your workspace\nEmail or password is incorrect.", ["mở '/'", "bấm 'Sign in'"],
             ["POST /api/auth/login 401"])
        shot(shots, "03-vao.png", "WELCOME, SUNNY\nSign out", ["mở '/'", "bấm 'Sign in'"], ["POST /api/auth/login 200"])

        print("1. Sơ đồ đúng")
        loi = kbc.kiem_so_do_that(feat, GOOD)
        check("sơ đồ mỗi ý trỏ đúng ảnh, chữ đúng màn hình: 0 lỗi", loi == [], "\n".join(loi))

        print("2. Mỗi kiểu sai phải bị bắt")

        def bad(name, change, must):
            d = copy.deepcopy(GOOD)
            change(d)
            loi = kbc.kiem_so_do_that(feat, d)
            check(name, any(must in x for x in loi), "\n".join(loi) or "(không báo lỗi)")

        bad("ý không trỏ ảnh nào", lambda d: d["trang-thai"][0].pop("anh"), "chưa trỏ ảnh")
        bad("lời giải thích không kèm chữ nào đối chiếu được", lambda d: d["trang-thai"][2].update(ten="Đã vào cửa hàng thành công"),
            "không có chữ nào đối chiếu được")
        bad("câu trích “…” không có trên màn hình", lambda d: d["trang-thai"][2].update(ten="Vào cửa hàng, hiện “Welcome to the shop”"),
            "không có trên màn hình")
        bad("tô đỏ (lỗi) mà ảnh không có dấu hiệu lỗi máy ghi", lambda d: d["trang-thai"][0].update(kieu="loi"), "tô đỏ")
        bad("tô xanh (thành công) mà ảnh có mã 401", lambda d: d["trang-thai"][1].update(kieu="ok"), "tô xanh")
        bad("mũi tên trỏ ảnh không phải của trạng thái đích", lambda d: d["chuyen"][1].update(anh=["02"]), "mũi tên tới")
        bad("mã máy chủ trả không khớp điều máy ghi", lambda d: d["chuyen"][0].update(nhan="500"), "500")
        bad("ghi điều KHÔNG hiện", lambda d: d["trang-thai"][0].update(ten="Sign in to your workspace, không hiện WELCOME, SUNNY"),
            "điều KHÔNG có")
        bad("nhãn trả về (tra-ve) cũng bị kiểm câu trích", lambda d: d["chuyen"][0].update(**{"tra-ve": "Báo “Wrong password”"}),
            "không có trên màn hình")
        bad("mã máy chủ đứng một mình, không kèm nghĩa (tiêu chí E1, Sunny duyệt 2026-12-17)",
            lambda d: d["chuyen"][0].update(nhan="Bấm Sign in → 401"), "đứng một mình")
        bad("chữ lẻ ('lỗi') không đối chiếu được", lambda d: d["trang-thai"][1].update(ten="lỗi"),
            "không có chữ nào đối chiếu được")

        print("2b. Lời thường kèm chữ màn hình: được phép (cách viết 20/11)")
        d = copy.deepcopy(GOOD)
        d["trang-thai"][2].update(ten="Vào cửa hàng, thấy “WELCOME, SUNNY”")
        d["chuyen"][0].update(nhan="Sai mật khẩu: máy chủ từ chối (401)")   # mã kèm nghĩa (tiêu chí E1, 2026-12-17)
        loi = kbc.kiem_so_do_that(feat, d)
        check("giải thích bằng lời thường + câu trích đúng màn hình / mã 401 kèm nghĩa: 0 lỗi", loi == [], "\n".join(loi))

        print("3. Không có ảnh máy chụp")
        bare = tmp / "evidence" / "demo" / "features" / "cu"
        (bare / "_src" / "so-do").mkdir(parents=True)
        (bare / "screenshots").mkdir()
        (bare / "_src" / "so-do" / "trang-thai.json").write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
        loi = kbc.kiem_ngoai_srs(bare)
        check("sơ đồ mà thư mục ảnh không có .chup.json: báo lỗi (trước đây bỏ qua)", any("không có ảnh nào chụp" in x for x in loi),
              "\n".join(loi) or "(không báo lỗi)")

        print("4. build-embed không ghi trang báo cáo khi bằng chứng sai")
        be = next(ROOT.glob(".*/skills/feature-exploration-report/scripts/build-embed.py"))
        src = bare / "_src" / "bao-cao-kham-pha.src.html"
        src.write_text('<html><head><style id="giao-dien-chuan"></style></head><body><h1>Báo cáo</h1>'
                       '<div class="diag" data-so-do="so-do/trang-thai.json"></div></body></html>', encoding="utf-8")
        out = bare / "bao-cao-kham-pha.html"
        r = subprocess.run([sys.executable, "-X", "utf8", str(be), "--src", str(src), "--out", str(out), "--shots", str(bare / "screenshots")],
                           capture_output=True, text=True, encoding="utf-8", timeout=300)
        check("thiếu ảnh máy chụp: build-embed thoát lỗi và KHÔNG ghi trang", r.returncode != 0 and not out.exists(),
              f"mã {r.returncode}, có trang: {out.exists()}\n{r.stdout[-400:]}{r.stderr[-400:]}")

        print("5. Sửa nguồn báo cáo rồi dựng lại được (trước đây: sửa xong không bao giờ dựng lại được)")
        # Self-contained: a fake feature with real PNGs, so this runs on every machine, also the tester kit (no project data).
        rb = tmp / "evidence" / "demo" / "features" / "dung-lai"
        (rb / "_src" / "so-do").mkdir(parents=True)
        (rb / "screenshots").mkdir()
        shot(rb / "screenshots", "01-form.png", "Sign in to your workspace\nSign in", ["mở '/'"], real=True)
        shot(rb / "screenshots", "02-sai.png", "Sign in to your workspace\nEmail or password is incorrect.", ["mở '/'", "bấm 'Sign in'"],
             ["POST /api/auth/login 401"], real=True)
        shot(rb / "screenshots", "03-vao.png", "WELCOME, SUNNY\nSign out", ["mở '/'", "bấm 'Sign in'"], ["POST /api/auth/login 200"], real=True)
        (rb / "_src" / "so-do" / "trang-thai.json").write_text(json.dumps(GOOD, ensure_ascii=False), encoding="utf-8")
        src = rb / "_src" / "bao-cao-kham-pha.src.html"
        body = ('<html><head><style id="giao-dien-chuan"></style></head><body><h1>Báo cáo</h1>'
                '<div class="diag" data-so-do="so-do/trang-thai.json"></div>'
                '<p class="khong-so-do" data-loai="tong-quan">Tính năng mẫu chỉ có một màn hình, không có sơ đồ tổng quan.</p>'
                '<p class="khong-so-do" data-loai="tuan-tu">Tính năng mẫu chỉ có một bước, không có sơ đồ tuần tự.</p>{}</body></html>')
        src.write_text(body.format(""), encoding="utf-8")
        out = rb / "bao-cao-kham-pha.html"

        def build():
            return subprocess.run([sys.executable, "-X", "utf8", str(be), "--src", str(src), "--out", str(out), "--shots", str(rb / "screenshots")],
                                  capture_output=True, text=True, encoding="utf-8", timeout=300)

        def stale():
            return [x for x in kbc.kiem_ngoai_srs(rb) if "chưa dựng ra" in x or "không dựng từ đúng nguồn" in x]
        has_pillow = subprocess.run([sys.executable, "-c", "import PIL"], capture_output=True).returncode == 0
        if not has_pillow:
            print("  (bỏ qua: Python này chưa có Pillow nên không dựng được báo cáo; cài bằng scripts/cai-dat-may-moi.py."
                  " GitHub và máy tester đã cài theo scripts/requirements-tu-dong.txt thì bài này chạy đủ)")
        if has_pillow:
            r = build()
            check("dựng lần đầu: có trang báo cáo", r.returncode == 0 and out.exists(), f"mã {r.returncode}\n{r.stdout[-600:]}{r.stderr[-400:]}")
            check("vừa dựng xong: không báo trang cũ", out.exists() and not stale(), "\n".join(stale()))
            src.write_text(body.format("<p>Thêm một câu giải thích sau khi sửa.</p>"), encoding="utf-8")
            check("sửa nguồn: kiểm thường báo trang đã cũ (để nhắc dựng lại)", bool(stale()), "(không báo)")
            r = build()
            check("dựng lại sau khi sửa nguồn: được, hết báo trang cũ", r.returncode == 0 and not stale(),
                  f"mã {r.returncode}\n{r.stdout[-600:]}{r.stderr[-400:]}\n" + "\n".join(stale()))

        print("7. Ảnh chụp lúc trang còn đang tải bị bắt (chỉ ảnh đang dùng làm bằng chứng)")
        lf = tmp / "evidence" / "demo" / "features" / "tai"
        (lf / "_src" / "so-do").mkdir(parents=True)
        (lf / "screenshots").mkdir()
        shot(lf / "screenshots", "01-vao.png", "Shop\nLoading your store…", ["mở '/'"])
        shot(lf / "screenshots", "02-xong.png", "Shop\nSmall things.", ["mở '/'"])
        shot(lf / "screenshots", "03-cu.png", "Đang tải dữ liệu...", ["mở '/'"])
        (lf / "_src" / "so-do" / "tong-quan.json").write_text(json.dumps({"loai": "tong-quan", "buoc": [{"nhan": "x", "anh": ["01"]}]}), encoding="utf-8")
        loi = kbc.loading_screenshot_errors(lf)
        check("ảnh đang dùng còn \"Loading your store…\": báo lỗi", any("01-vao.png" in x for x in loi), "\n".join(loi) or "(không báo)")
        check("ảnh đã tải xong và ảnh cũ không dùng: không báo", not any("02-xong" in x or "03-cu" in x for x in loi), "\n".join(loi))
        (lf / "_src" / "so-do" / "tong-quan.json").write_text(json.dumps({"loai": "tong-quan", "buoc": [{"nhan": "x", "anh": ["02"]}]}), encoding="utf-8")
        check("trỏ sang ảnh đã tải xong: hết lỗi", kbc.loading_screenshot_errors(lf) == [], "\n".join(kbc.loading_screenshot_errors(lf)))

        print("6. Bước đầu máy ghi viết hoa \"Điền …\" vẫn được đọc")
        lam = "Điền `Email address`: `SHOPPER@SUNNY.TEST`, nhấn phím `Enter`"
        check("gia_tri_go đọc được giá trị ở bước đầu (chữ Đ hoa)", kbc.gia_tri_go(lam) == ["SHOPPER@SUNNY.TEST"], repr(kbc.gia_tri_go(lam)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
