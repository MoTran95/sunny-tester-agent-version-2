#!/usr/bin/env python3
"""Tạo `.env` (nếu chưa có) và ghi tài khoản test của dự án hiện tại vào đó.

Claude chạy lệnh này khi vào dự án lần đầu trên máy (CLAUDE.md bước 0): hỏi người dùng tên đăng nhập, mật khẩu
(địa chỉ nếu chưa có) trong chat rồi ghi (mật khẩu qua stdin). Người dùng chọn: gõ thẳng trong chat (dễ nhất) hoặc gõ ẩn ở terminal
(`--go-mat-khau`, getpass; AI không tự chạy cờ này).
ID tài khoản (`--ma`) là nhãn nội bộ AI tự đặt, không hỏi người dùng (Sunny chốt 2026-12-18): dự án đã có test case/script
gọi ID nào thì dùng đúng ID đó; dự án mới thì theo vai trò (KH01 khách, NV01 nhân viên, AD01 quản trị). Thiếu `--ma` mà có
`--user`: dùng ID của tên đăng nhập đó nếu đã lưu, không thì KHnn trống đầu tiên. ID đang là của tài khoản khác thì dừng
(không ghi đè âm thầm), trừ khi có `--thay`.

  python -X utf8 scripts/nhap-tai-khoan.py --trang-thai                 # khóa nào có/trống (không in giá trị)
  python -X utf8 scripts/nhap-tai-khoan.py --url https://staging...      # tạo .env + ghi địa chỉ
  python -X utf8 scripts/nhap-tai-khoan.py --ma NV01 --user nv01@vd.com  # ghi tên đăng nhập (mật khẩu để trống)
  python -X utf8 scripts/nhap-tai-khoan.py --ma NV01 --go-mat-khau       # NGƯỜI DÙNG chạy trong terminal: gõ ẩn mật khẩu
  ... --mat-khau-tu-stdin   # chỉ khi người dùng chọn gửi mật khẩu qua chat: đọc một dòng từ stdin

Khóa: `<TIỀN_TỐ>_URL`, `<TIỀN_TỐ>_<MÃ>_USER`, `<TIỀN_TỐ>_<MÃ>_PASSWORD` (tiền tố lấy từ `testing/<dự-án>/auto-config.json`,
chưa có thì từ slug). Giữ nguyên các dòng khác của `.env`. Không bao giờ in mật khẩu hay tên đăng nhập.
"""
import argparse
import getpass
import io
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, ".env")
HEADER = ("# Tài khoản test trên máy này (không commit, đã có trong .gitignore). Mẫu khóa: .env.example.\n"
          "# Sửa bằng: python -X utf8 scripts/nhap-tai-khoan.py --ma <MÃ> --user <tên đăng nhập>\n")


def project_slug(arg):
    if arg:
        return arg
    f = os.path.join(ROOT, ".du-an-hien-tai")
    if not os.path.exists(f):
        sys.exit("Chưa có .du-an-hien-tai; truyền --project <slug>.")
    return io.open(f, encoding="utf-8").read().strip()


def env_prefix(slug):
    cfg = os.path.join(ROOT, "testing", slug, "auto-config.json")
    if os.path.exists(cfg):
        try:
            p = json.load(io.open(cfg, encoding="utf-8")).get("env_prefix", "")
            if p and "<" not in p:
                return p.rstrip("_")
        except ValueError:
            pass
    return slug.upper().replace("-", "_")


def read_lines():
    if not os.path.exists(ENV):
        return None
    return io.open(ENV, encoding="utf-8").read().replace("\r\n", "\n").split("\n")


def parse(lines):
    out = {}
    for line in lines or []:
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def set_key(lines, slug, prefix, key, value):
    """Đổi dòng `key=` nếu có; chưa có thì thêm vào khối của dự án (tạo khối ở cuối nếu chưa có)."""
    for i, line in enumerate(lines):
        if line.strip().split("=", 1)[0].strip() == key and "=" in line and not line.strip().startswith("#"):
            lines[i] = f"{key}={value}"
            return
    last = None
    for i, line in enumerate(lines):
        if line.strip().startswith(prefix + "_") or line.strip() == f"# Dự án {slug}":
            last = i
    if last is None:
        while lines and lines[-1] == "":
            lines.pop()
        lines += ["", f"# Dự án {slug}", f"{key}={value}"]
    else:
        lines.insert(last + 1, f"{key}={value}")


def ask_password():
    for _ in range(3):
        p1 = getpass.getpass("Mật khẩu (gõ không hiện chữ, Enter để xong): ")
        if not p1:
            print("Mật khẩu trống, gõ lại.")
            continue
        if getpass.getpass("Gõ lại mật khẩu để chắc chắn: ") == p1:
            return p1
        print("Hai lần gõ không khớp, gõ lại.")
    sys.exit("Không ghi mật khẩu (gõ sai 3 lần).")


def check_value(name, value):
    if "\n" in value or "\r" in value:
        sys.exit(f"{name} không được có xuống dòng.")
    if value != value.strip():
        sys.exit(f"{name} có khoảng trắng ở đầu/cuối: .env sẽ cắt mất, nên không ghi. Kiểm tra lại giá trị.")
    if value[:1] in ("'", '"') or value[-1:] in ("'", '"'):
        # bộ đọc .env (test_automation/config.read_env) bỏ dấu nháy ở hai đầu: ghi vào sẽ thành giá trị khác
        sys.exit(f"{name} bắt đầu hoặc kết thúc bằng dấu nháy (' hoặc \"): .env sẽ cắt mất dấu này, nên không ghi. "
                 "Sửa tay .env cũng bị cắt như vậy: đổi mật khẩu trên hệ thống thử sang giá trị không có nháy ở hai đầu.")


def clean_code(raw):
    """Gợi ý ID hợp lệ từ ID người dùng gõ: bỏ dấu tiếng Việt, bỏ ký tự khác chữ và số, viết hoa ('khách-1' -> 'KHACH1')."""
    s = unicodedata.normalize("NFD", raw.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Za-z0-9]", "", s).upper()


def auto_code(env, prefix, user):
    """ID của tên đăng nhập này nếu đã lưu; không thì KH01, KH02… đầu tiên còn trống."""
    for k, v in env.items():
        m = re.match(rf"{re.escape(prefix)}_([A-Za-z0-9]+)_USER$", k)
        if m and v.strip().casefold() == user.strip().casefold():
            return m.group(1)
    n = 1
    while f"{prefix}_KH{n:02d}_USER" in env:
        n += 1
    return f"KH{n:02d}"


def free_code(env, prefix, code):
    """ID trống kế tiếp cùng phần chữ: KH01 -> KH02, KH03…; ADMIN -> ADMIN2…"""
    m = re.fullmatch(r"([A-Z]*?)(\d*)", code)
    head, num = (m.group(1), m.group(2)) if m else (code, "")
    width = len(num) or 1
    n = int(num) + 1 if num else 2
    while f"{prefix}_{head}{n:0{width}d}_USER" in env:
        n += 1
    return f"{head}{n:0{width}d}"


def status(env, prefix):
    keys = sorted(k for k in env if k.startswith(prefix + "_"))
    if not keys:
        print(f"Chưa có tài khoản nào của dự án (tiền tố {prefix}_).")
        return
    for k in keys:
        print(f"  {k}: {'có giá trị' if env[k] else 'TRỐNG'}")
    codes = sorted({m.group(1) for k in keys for m in [re.match(rf"{re.escape(prefix)}_([A-Za-z0-9]+)_PASSWORD$", k)] if m and env[k]})
    print("Tài khoản dùng được: " + (", ".join(codes) if codes else "(chưa có)"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project")
    ap.add_argument("--url", help="địa chỉ môi trường thử")
    ap.add_argument("--ma", help="ID tài khoản (nhãn nội bộ AI tự đặt), chữ và số, ví dụ KH01, NV01, AD01; bỏ trống thì tự đặt")
    ap.add_argument("--user", help="tên đăng nhập / email")
    ap.add_argument("--go-mat-khau", action="store_true", help="hỏi mật khẩu gõ ẩn (chỉ chạy trong cửa sổ terminal có người gõ)")
    ap.add_argument("--mat-khau-tu-stdin", action="store_true", help="đọc mật khẩu từ một dòng stdin (khi người dùng chọn gửi qua chat)")
    ap.add_argument("--thay", action="store_true", help="cố ý thay tài khoản đang giữ ID này bằng tên đăng nhập mới")
    ap.add_argument("--trang-thai", action="store_true")
    a = ap.parse_args()

    slug = project_slug(a.project)
    prefix = env_prefix(slug)
    lines = read_lines()
    created = lines is None
    if a.trang_thai:
        print(f"Dự án: {slug} · .env: {'chưa có' if created else 'có'}")
        status(parse(lines), prefix)
        return 0
    if created:
        lines = HEADER.rstrip("\n").split("\n")

    if a.url:
        check_value("Địa chỉ", a.url)
        set_key(lines, slug, prefix, f"{prefix}_URL", a.url.rstrip("/"))
    if not a.ma and a.user:
        a.ma = auto_code(parse(lines), prefix, a.user)
        print(f"Tự đặt ID tài khoản {a.ma} (nhãn nội bộ, người dùng không cần biết).")
    if a.ma:
        code = a.ma.upper()
        if not re.fullmatch(r"[A-Z0-9]+", code):
            goi_y = clean_code(a.ma)
            sys.exit(f"ID tài khoản \"{a.ma}\" chưa đúng dạng: ID chỉ gồm chữ không dấu và số, không gạch, không khoảng trắng. "
                     + (f"Dùng \"{goi_y}\" được không? " if goi_y else "Ví dụ: KH01, NV01, ADMIN. ")
                     + "ID chỉ là tên ngắn bộ kit dùng để gọi tài khoản này, không phải tên đăng nhập.")
        if a.user:
            check_value("Tên đăng nhập", a.user)
            cu = parse(lines).get(f"{prefix}_{code}_USER", "")
            if cu and cu.strip().casefold() != a.user.strip().casefold() and not a.thay:
                # trước 2026-12-18 ghi đè âm thầm: test chạy nhầm tài khoản mà không ai biết
                sys.exit(f"ID {code} đang là của một tài khoản khác (tên đăng nhập khác tên vừa đưa), nên chưa ghi để không mất tài khoản đó. "
                         f"Muốn THÊM tài khoản mới thì dùng ID khác, ví dụ {free_code(parse(lines), prefix, code)}. "
                         f"Muốn THAY tài khoản đang giữ ID {code} bằng tài khoản mới thì chạy lại lệnh kèm --thay.")
            set_key(lines, slug, prefix, f"{prefix}_{code}_USER", a.user)
        pw = None
        if a.mat_khau_tu_stdin:
            pw = sys.stdin.readline().rstrip("\r\n")
        elif a.go_mat_khau:
            pw = ask_password()
        if pw:
            check_value("Mật khẩu", pw)
            set_key(lines, slug, prefix, f"{prefix}_{code}_PASSWORD", pw)
        elif not parse(lines).get(f"{prefix}_{code}_PASSWORD"):
            set_key(lines, slug, prefix, f"{prefix}_{code}_PASSWORD", "")
            print(f"Chưa có mật khẩu {code}: hỏi người dùng mật khẩu, cho chọn gõ thẳng trong chat (rồi chạy lại lệnh này kèm --ma {code} --mat-khau-tu-stdin) hoặc gõ ẩn ở terminal (--ma {code} --go-mat-khau, người dùng tự chạy).")

    text = "\n".join(lines).rstrip("\n") + "\n"
    io.open(ENV, "w", encoding="utf-8", newline="\n").write(text)
    print(("Đã tạo" if created else "Đã cập nhật") + f" .env (dự án {slug}, không in giá trị):")
    status(parse(lines), prefix)
    return 0


if __name__ == "__main__":
    sys.exit(main())
