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
import tempfile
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


def shot(folder, name, screen, steps, responses=(), boxes=()):
    img = folder / name
    img.write_bytes(b"\x89PNG fake " + name.encode())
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
        {"so": 1, "tu": "form", "den": "loi", "nhan": "401", "anh": ["02"]},
        {"so": 2, "tu": "form", "den": "shop", "nhan": "200", "anh": ["03"]},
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
        bad("chữ lẻ ('lỗi') không đối chiếu được", lambda d: d["trang-thai"][1].update(ten="lỗi"),
            "không có chữ nào đối chiếu được")

        print("2b. Lời thường kèm chữ màn hình: được phép (cách viết 20/11)")
        d = copy.deepcopy(GOOD)
        d["trang-thai"][2].update(ten="Vào cửa hàng, thấy “WELCOME, SUNNY”")
        d["chuyen"][0].update(nhan="Sai mật khẩu: máy chủ trả 401")
        loi = kbc.kiem_so_do_that(feat, d)
        check("giải thích bằng lời thường + câu trích đúng màn hình / mã 401: 0 lỗi", loi == [], "\n".join(loi))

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

        print("5. Kiểm trước khi dựng không đòi trang đã dựng (trước đây: sửa nguồn xong không bao giờ dựng lại được)")
        # any real feature folder with machine-taken screenshots (no project name written here: this file ships to testers)
        that = next((f for f in sorted(ROOT.glob("evidence/*/features/*"))
                     if (f / "screenshots").is_dir() and any((f / "screenshots").glob("*.chup.json"))), None)
        if that is not None:
            ban = tmp / that.relative_to(ROOT)
            shutil.copytree(that, ban)
            (ban / "bao-cao-kham-pha.html").unlink(missing_ok=True)   # trang chưa dựng / cũ
            cu = [x for x in kbc.kiem_ngoai_srs(ban) if "chưa dựng ra" in x or "không dựng từ đúng nguồn" in x]
            moi = [x for x in kbc.kiem_ngoai_srs(ban, check_built_page=False) if "chưa dựng ra" in x or "không dựng từ đúng nguồn" in x]
            check("kiểm thường (hook, check-srs) vẫn báo trang chưa dựng", bool(cu), "(không báo)")
            check("kiểm trước khi dựng (build-embed) không báo trang chưa dựng", not moi, "\n".join(moi))
        else:
            print("  (bỏ qua: repo chưa có tính năng nào có ảnh máy chụp)")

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
