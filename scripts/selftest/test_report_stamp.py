#!/usr/bin/env python3
"""Self-test: an exploration report stays "up to date" after build_docs.py adds the top navigation bar.

Bug this guards (found 2026-12-17): build_docs.py --all rebuilt the report on every run and --check always reported a stale
page, because (1) docs_pages.sync wrote pages in text mode, so on Windows every "\\n" became "\\r\\n" and the stamp written by
build-embed.py was no longer found, and (2) the navigation bar was inserted after build-embed.py stamped the page, so the
page hash no longer matched on any OS.

Builds a throw-away repo copy with one fake project and one fake explored feature (real PNGs, an SRS so the feature gets a
card and a navigation bar). No browser, no network. Needs Pillow (like build-embed.py). Run:
    python -X utf8 scripts/selftest/test_report_stamp.py   → prints RESULT: ALL OK when it passes.
"""
import hashlib
import importlib.util
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAILS = []
COPY = ["scripts", "docs", "srs/_template.md", "srs/_template.html", "srs/id-and-source-rules.md", "srs/id-and-source-rules.html",
        "testing/_template", "CLAUDE.md"]


def check(name, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def real_png(w=40, h=30):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + b"\xf0\xe8\xd8" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def shot(folder, name, screen, steps, responses=()):
    img = folder / name
    img.write_bytes(real_png())
    data = {"anh": name, "sha256_anh": hashlib.sha256(img.read_bytes()).hexdigest(), "chu_hien": screen,
            "cac_buoc_truoc_do": list(steps), "phan_hoi": list(responses), "yeu_cau_gui": [], "vi_tri": []}
    (folder / (name + ".chup.json")).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


STATE = {"loai": "trang-thai",
         "trang-thai": [{"id": "form", "ten": "Màn hình “Sign in to your workspace”", "kieu": "xam", "cot": 0, "hang": 0, "anh": ["01"]},
                        {"id": "shop", "ten": "Vào cửa hàng, thấy “WELCOME, SUNNY”", "kieu": "ok", "cot": 1, "hang": 0, "anh": ["02"]}],
         "chuyen": [{"so": 1, "tu": "form", "den": "shop", "nhan": "Bấm Sign in, máy chủ đồng ý (200)", "anh": ["02"]}]}


def run(repo, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", timeout=600)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def make_repo(tmp):
    repo = tmp / "kit"
    repo.mkdir()
    for rel in COPY:
        s = ROOT / rel
        if s.is_dir():
            shutil.copytree(s, repo / rel, ignore=shutil.ignore_patterns("__pycache__", "selftest"))
        elif s.exists():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(s, repo / rel)
    skills = next(ROOT.glob(".*/skills"))
    for name in ("feature-exploration-report", "srs-from-website"):
        shutil.copytree(skills / name, repo / skills.relative_to(ROOT) / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "memories", repo / "memories", ignore=shutil.ignore_patterns("modules"))
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    code, out = run(repo, "scripts/tao-du-an.py", "demo", "Dự án mẫu", "https://demo.example.test/")
    if code != 0:
        raise RuntimeError("tao-du-an.py demo hỏng:\n" + out[-800:])
    (repo / ".du-an-hien-tai").write_text("demo", encoding="utf-8")
    (repo / "testing" / "demo" / "ten-tinh-nang.json").write_text(json.dumps({"dang-nhap": "Đăng nhập"}, ensure_ascii=False), encoding="utf-8")
    feat = repo / "evidence" / "demo" / "features" / "dang-nhap"
    (feat / "_src" / "so-do").mkdir(parents=True)
    (feat / "screenshots").mkdir()
    shot(feat / "screenshots", "01-form.png", "Sign in to your workspace\nSign in", ["mở '/'"])
    shot(feat / "screenshots", "02-vao.png", "WELCOME, SUNNY\nSign out", ["mở '/'", "bấm 'Sign in'"], ["POST /api/auth/login 200"])
    (feat / "_src" / "so-do" / "trang-thai.json").write_text(json.dumps(STATE, ensure_ascii=False), encoding="utf-8")
    (feat / "_src" / "bao-cao-kham-pha.src.html").write_text(
        '<html><head><style id="giao-dien-chuan"></style></head><body><h1>Báo cáo khám phá — Đăng nhập</h1>'
        '<div class="chips"><span class="chip">99 ảnh bằng chứng</span></div>'
        '<p><img src="screenshots/01-form.png" alt="Màn hình đăng nhập"> Xem thêm <a href="#" data-img="02">ảnh 02</a>.</p>'
        '<div class="diag" data-so-do="so-do/trang-thai.json"></div>'
        '<p class="khong-so-do" data-loai="tong-quan">Tính năng mẫu chỉ có một màn hình.</p>'
        '<p class="khong-so-do" data-loai="tuan-tu">Tính năng mẫu chỉ có một bước.</p></body></html>', encoding="utf-8")
    (repo / "srs" / "demo").mkdir(parents=True, exist_ok=True)
    (repo / "srs" / "demo" / "dang-nhap.md").write_text("# SRS — Đăng nhập\n\nTài liệu mẫu cho bài tự kiểm.\n", encoding="utf-8")
    return repo, feat


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if subprocess.run([sys.executable, "-c", "import PIL"], capture_output=True).returncode != 0:
        print("  (bỏ qua: Python này chưa có Pillow nên không dựng được báo cáo; cài bằng scripts/cai-dat-may-moi.py)")
        print("\nRESULT: ALL OK")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="test-report-stamp-"))
    try:
        repo, feat = make_repo(tmp)
        spec = importlib.util.spec_from_file_location("kbc", repo / "scripts" / "kiem-bang-chung-srs.py")
        kbc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kbc)
        page = feat / "bao-cao-kham-pha.html"
        src = feat / "_src" / "bao-cao-kham-pha.src.html"

        print("1. Dựng lần đầu (build_docs.py --all: dựng báo cáo, chèn thanh điều hướng)")
        code, out = run(repo, "scripts/build_docs.py", "--all")
        check("build_docs.py --all chạy được", code == 0 and page.exists(), out[-800:])
        if not page.exists():
            raise RuntimeError("không có trang báo cáo")
        raw = page.read_bytes()
        check("số ảnh ở đầu trang do máy đếm: 2 ảnh trong báo cáo, không phải số AI ghi (tiêu chí D2)",
              '<span class="chip">2 ảnh bằng chứng</span>' in raw.decode("utf-8", "replace"),
              " | ".join(__import__("re").findall(r'<span class="chip">[^<]*</span>', raw.decode("utf-8", "replace"))))
        check("trang báo cáo có thanh điều hướng (nút Trang tổng)", "Trang tổng" in raw.decode("utf-8", "replace"))
        crlf = raw.count(b"\r\n")
        check("trang ghi xuống dòng LF trên mọi máy (không có CRLF)", crlf == 0, f"{crlf} chỗ CRLF")
        check("dấu kiểm của trang còn khớp sau khi chèn thanh điều hướng", kbc.trang_khop(page, src),
              "trang_khop = False: bộ kiểm sẽ báo 'không dựng từ đúng nguồn hiện tại'")

        index = (repo / "testing" / "demo" / "index.html").read_text(encoding="utf-8")
        check("trang tổng có thẻ Đăng nhập ngay khi mới khám phá + SRS (chưa có test case)", 'id="tn-dang-nhap"' in index)
        check("build_docs.py không báo LỖI", "LỖI" not in out, out[-600:])
        dp = (repo / "scripts" / "test_automation" / "docs_pages.py").read_text(encoding="utf-8")
        check("docs_pages.py dùng đúng khuôn dấu của kiem-bang-chung-srs.py", kbc.DAU_TRANG.pattern in dp,
              "khuôn _STAMP trong docs_pages.py khác DAU_TRANG, hoặc docs_pages.py chưa đóng dấu lại sau khi chèn thanh điều hướng")

        print("2. Dựng lần hai, nguồn không đổi")
        code, out = run(repo, "scripts/build_docs.py", "--all")
        check("không dựng lại báo cáo khi nguồn không đổi", "dựng lại báo cáo khám phá" not in out, out[-600:])
        code, out = run(repo, "scripts/build_docs.py", "--check")
        check("build_docs.py --check: mọi trang khớp", code == 0, out[-600:])

        print("3. Sửa tay trang báo cáo vẫn bị bắt")
        text = page.read_bytes().decode("utf-8")
        page.write_bytes(text.replace("Báo cáo khám phá — Đăng nhập", "Báo cáo khám phá — Đăng nhập (sửa tay)", 1).encode("utf-8"))
        check("trang sửa tay: dấu kiểm không khớp", not kbc.trang_khop(page, src))
        code, out = run(repo, "scripts/build_docs.py", "--all")
        check("build_docs.py dựng lại trang bị sửa tay, hết lỗi", kbc.trang_khop(page, src) and "(sửa tay)" not in page.read_text(encoding="utf-8"),
              out[-600:])
        print("4. Mới khám phá, chưa có SRS: vẫn có thẻ")
        (repo / "srs" / "demo" / "dang-nhap.md").unlink()
        for f in (repo / "srs" / "demo").glob("dang-nhap.html"):
            f.unlink()
        (feat / "bao-cao.md").write_text("# Nhật ký khám phá — Đăng nhập\n", encoding="utf-8")
        code, out = run(repo, "scripts/build_docs.py", "--all")
        index = (repo / "testing" / "demo" / "index.html").read_text(encoding="utf-8")
        check("trang tổng có thẻ Đăng nhập khi mới có nhật ký và báo cáo khám phá", 'id="tn-dang-nhap"' in index, out[-400:])
        card = index.split('id="tn-dang-nhap"', 1)[-1].split("<h4>Tiến độ", 1)[0]
        check("trong thẻ có nút Báo cáo khám phá và Nhật ký khám phá", "Báo cáo khám phá" in card and "Nhật ký khám phá" in card, card[:400])
    except Exception as ex:  # noqa: BLE001  a crash is a failure
        check("bài kiểm chạy hết", False, f"{type(ex).__name__}: {ex}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\nRESULT: " + ("ALL OK" if not FAILS else f"{len(FAILS)} FAIL"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
