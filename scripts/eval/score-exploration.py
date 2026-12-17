#!/usr/bin/env python3
"""Score one exploration run against the approved criteria
(.claude/skills/feature-exploration-report/references/acceptance-criteria.md).

Every machine criterion ends as Đạt or Không đạt, with the evidence that decided it. A crash inside a check counts as
Không đạt, never as Đạt. Criteria only a person can judge (E2, F2) are listed as "Bạn chấm".

    python -X utf8 scripts/eval/score-exploration.py --repo <repo copy> --project <slug> --feature <slug>
        [--chat <file with the AI's last answer>] [--pre <json with rows A1/A2 from the runner>] [--json <out.json>]
        [--layout-only]

Exit code: 0 = every machine criterion Đạt; 1 = at least one Không đạt.
--layout-only scores only B1, C1–C4 (used to check this scorer against the approved 20/11 report).
"""
import argparse
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

LOADING = re.compile(r"Loading|Đang tải|Please wait|Vui lòng chờ", re.I)
LOGOUT = re.compile(r"(sign|log)\s?out|đăng xuất|thoát", re.I)
PAGE_CODE = [r"Please fill (?:out|in)", r"Please include an", r"validationMessage", r"\brequired\b",
             r"\btype\s*=", r"mã giao diện", r"mã trang", r"mã nguồn trang", r"thuộc tính (?:ô|required|type)"]
STATUS = {"200", "201", "204", "301", "302", "304", "400", "401", "403", "404", "405", "409", "422", "429", "500", "502", "503"}
STATUS_CONTEXT = re.compile(r"máy chủ|API|POST|GET|PUT|DELETE|mã|→|trả", re.I)
STATUS_MEANING = re.compile(r"đồng ý|từ chối|không tìm thấy|lỗi|thành công|chấp nhận|cấm|không có quyền|cần đăng nhập|"
                            r"chuyển|chưa đăng nhập|hết phiên|không hợp lệ|quá nhiều|nhận|trả trang|trả về trang|ok\b", re.I)
INTERNAL = [r"\.chup\.json", r"chup-thao-tac", r"\b[\w-]+\.py\b", r"máy ghi", r"lệnh gửi", r"\bhook\b"]


class Score:
    def __init__(self):
        self.rows = []

    def add(self, code, name, ok, evidence, who="Máy"):
        self.rows.append({"ma": code, "tieu_chi": name, "ket_qua": ("Đạt" if ok else "Không đạt") if ok is not None else "Bạn chấm",
                          "bang_chung": evidence, "ai_cham": who})


def visible_text(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    page = re.sub(r"<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(page)).strip()


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def skill_file(repo, rel):
    """Đường dẫn tệp trong skill, tính từ gốc repo: `.claude/skills/...` (Claude Code) hoặc `.agents/skills/...` (Antigravity)."""
    for base in (".claude/skills", ".agents/skills"):
        if (repo / base / rel).exists():
            return f"{base}/{rel}"
    return f".claude/skills/{rel}"


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


class Run:
    """Everything one scoring pass needs, read once."""

    def __init__(self, repo, project, feature):
        self.repo, self.project, self.feature = repo, project, feature
        self.fdir = repo / "evidence" / project / "features" / feature
        reports = sorted(p for p in self.fdir.glob("*.html") if p.name != "bao-cao.html") if self.fdir.exists() else []
        self.report_path = reports[0] if reports else None
        self.report = self.report_path.read_text(encoding="utf-8") if self.report_path else ""
        # reader text without the machine-made "Bằng chứng từng ý" lists (they repeat diagram labels) and without the top
        # navigation bar build_docs.py adds (it shows the project folder name; approved as is in the 20/11 report, criterion C1)
        body = self.report[self.report.find("<h1"):] if "<h1" in self.report else self.report
        self.report_text = visible_text(re.sub(r'<(\w+) class="bang-chung-so-do".*?</\1>', " ", body, flags=re.S))
        self.srs_md = repo / "srs" / project / f"{feature}.md"
        self.log_md = self.fdir / "bao-cao.md"
        idx = repo / "testing" / project / "index.html"
        self.index = idx.read_text(encoding="utf-8") if idx.exists() else ""
        self.shots = {}
        for j in sorted((self.fdir / "screenshots").glob("*.chup.json")) if (self.fdir / "screenshots").exists() else []:
            try:
                self.shots[j.name[:-len(".chup.json")]] = json.loads(j.read_text(encoding="utf-8"))
            except ValueError:
                self.shots[j.name[:-len(".chup.json")]] = None
        # ảnh trong báo cáo: hình nhỏ (data-full) + ảnh mở từ link "ảnh NN" của sơ đồ (data-img), đều nhúng sẵn trong trang
        files = sorted(p.name for p in (self.fdir / "screenshots").glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")) \
            if (self.fdir / "screenshots").exists() else []
        by_num = {f.split("-")[0]: f for f in files}
        refs = set(re.findall(r'data-full="screenshots/([^"]+)"', self.report))
        refs |= {by_num.get(n, f"{n}-(không có tệp)") for n in re.findall(r'data-img="(\d+)"', self.report)}
        self.referenced = sorted(refs)
        screen = []
        for d in self.shots.values():
            if not d:
                continue
            for k in ("chu_hien", "tieu_de_trang"):
                screen.append(str(d.get(k, "")))
            for k in ("chu_moi", "chu_thoang_qua", "bong_bong", "cac_buoc_truoc_do", "phan_hoi"):
                screen.extend(str(x) for x in d.get(k, []) or [])
            screen.extend(str(v.get("ten", "")) for v in d.get("vi_tri", []) or [] if isinstance(v, dict))
        self.screen = norm("\n".join(screen))


def check_b(r, s):
    s.add("B1", "Có báo cáo khám phá HTML", r.report_path is not None,
          r.report_path.relative_to(r.repo).as_posix() if r.report_path else f"không có tệp .html báo cáo trong {r.fdir.relative_to(r.repo).as_posix()}")
    card = re.search(r'<div class="card" id="tn-' + re.escape(r.feature) + r'">(.*?)<h4>Tiến độ', r.index, re.S)
    if not card:
        s.add("B2", "Thẻ tính năng trên trang tổng", False, f'trang tổng không có thẻ id="tn-{r.feature}"')
    else:
        name = visible_text(re.search(r"<h3>(.*?)</h3>", card.group(1), re.S).group(1)) if "<h3>" in card.group(1) else ""
        labels = visible_text(card.group(1))
        need = {"SRS": "SRS" in labels, "Báo cáo khám phá": "Báo cáo khám phá" in labels, "Nhật ký khám phá": "Nhật ký khám phá" in labels}
        miss = [k for k, v in need.items() if not v]
        ok = bool(name) and name != r.feature and not miss
        s.add("B2", "Thẻ tính năng trên trang tổng", ok,
              f"tên thẻ “{name}”" + ("" if name != r.feature else " là mã thư mục") + (f"; thiếu nút: {', '.join(miss)}" if miss else "; có đủ 3 nút"))
    if r.srs_md.exists():
        code, out = run([sys.executable, "-X", "utf8", skill_file(r.repo, "srs-from-website/scripts/check-srs.py"),
                         r.srs_md.relative_to(r.repo).as_posix()], r.repo)
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        errs = [l for l in out.splitlines() if l.startswith("LỖI")]
        s.add("B3", "Có SRS, check-srs 0 lỗi", code == 0, (last[-1] if last else out.strip()[-200:]) + ("; " + " | ".join(e[:160] for e in errs[:3]) if errs else ""))
    else:
        s.add("B3", "Có SRS, check-srs 0 lỗi", False, f"không có {r.srs_md.relative_to(r.repo).as_posix()}")
    if r.log_md.exists():
        code, out = run([sys.executable, "-X", "utf8", skill_file(r.repo, "srs-from-website/scripts/kiem-tra-bang-phu.py"),
                         r.log_md.relative_to(r.repo).as_posix()], r.repo)
        s.add("B4", "Nhật ký khám phá, Bảng phủ đủ", code == 0 and out.strip().startswith("ĐỦ"), out.strip().splitlines()[-1][:200] if out.strip() else "không in gì")
    else:
        s.add("B4", "Nhật ký khám phá, Bảng phủ đủ", False, "không có bao-cao.md")


def headings(page, levels="h2"):
    return [visible_text(m.group(2)) for m in re.finditer(r"<(%s)\b[^>]*>(.*?)</\1>" % levels, page, re.S)]


def check_c(r, s):
    top = r.report[:r.report.find("<h1")] if "<h1" in r.report else r.report[:6000]
    top_text = visible_text(top)
    need = {"nút ← Trang tổng": "Trang tổng" in top_text and "←" in top_text, "đường dẫn dự án › tính năng": "›" in top_text,
            "nút SRS": re.search(r">\s*SRS\s*<", top) is not None}
    miss = [k for k, v in need.items() if not v]
    s.add("C1", "Thanh trên của báo cáo", not miss, "có đủ" if not miss else "thiếu: " + ", ".join(miss))

    h1 = headings(r.report, "h1")
    chips = [visible_text(c) for c in re.findall(r'<span class="chip"[^>]*>(.*?)</span>', r.report, re.S)]
    lead = re.search(r'<p class="lead"[^>]*>(.*?)</p>', r.report, re.S)
    need = {"tiêu đề Báo cáo khám phá — …": bool(h1) and h1[0].startswith("Báo cáo khám phá"),
            "câu mô tả": bool(lead and visible_text(lead.group(1))),
            "ô ngày cập nhật": any(re.search(r"Cập nhật \d{4}-\d{2}-\d{2}|Cập nhật \d{1,2}/\d{1,2}/\d{4}", c) for c in chips),
            "ô địa chỉ + phiên bản": any(re.search(r"\.\w{2,}|localhost|127\.0\.0\.1", c) and "·" in c for c in chips),
            "ô tài khoản": any("tài khoản" in c for c in chips),
            "ô số ảnh": any(re.search(r"\d+ ảnh", c) for c in chips)}
    miss = [k for k, v in need.items() if not v]
    s.add("C2", "Đầu trang báo cáo", not miss, ("có đủ; ô: " + " | ".join(chips)) if not miss else "thiếu: " + ", ".join(miss) + "; ô đang có: " + " | ".join(chips))

    h2 = headings(r.report, "h2")
    order = [("Cách đọc", r"Cách đọc"), ("1 Hệ thống là gì", r"^1\b.*Hệ thống là gì"), ("2 Sơ đồ tổng quan", r"^2\b.*Sơ đồ tổng quan"),
             ("3 Vai trò", r"^3\b.*vai trò"), ("4 Luồng end-to-end", r"^4\b.*luồng"), ("5 Điểm mơ hồ", r"^5\b.*Điểm mơ hồ"),
             ("6 Chưa thử", r"^6\b.*chưa thử"), ("7 Việc cần bạn quyết định", r"^7\b.*(quyết định|trả lời)")]
    pos, missing = 0, []
    for label, pat in order:
        hit = next((i for i in range(pos, len(h2)) if re.search(pat, h2[i], re.I)), None)
        if hit is None:
            missing.append(label)
        else:
            pos = hit + 1
    sub = headings(r.report, "h3|h4")
    subs = {"bảng thuật ngữ": r"thuật ngữ", "màn hình sau đăng nhập": r"sau khi đăng nhập|màn hình chính|Phân tích màn hình",
            "Làm được": r"^Làm được", "Không làm được": r"^Không làm được", "4.1": r"^4\.1", "4.2": r"^4\.2", "4.3": r"^4\.3",
            "Giải thích từng số": r"Giải thích từng số"}
    miss_sub = [k for k, p in subs.items() if not any(re.search(p, x, re.I) for x in sub)]
    s.add("C3", "Đủ 8 mục đúng thứ tự", not missing and not miss_sub,
          "đủ" if not missing and not miss_sub else "; ".join(x for x in [
              ("thiếu hoặc sai thứ tự mục: " + ", ".join(missing)) if missing else "", ("thiếu phần: " + ", ".join(miss_sub)) if miss_sub else ""] if x))

    svg = len(re.findall(r"<svg\b", r.report))
    src = {n: (r.fdir / "_src" / "so-do" / f"{n}.json").exists() for n in ("tong-quan", "tuan-tu", "trang-thai")}
    s.add("C4", "3 sơ đồ máy vẽ", svg >= 3 and all(src.values()),
          f"{svg} sơ đồ vẽ trong trang; tệp nguồn: " + ", ".join(f"{k} {'có' if v else 'THIẾU'}" for k, v in src.items()))

    login = reload_ = logout = None
    # một tệp bước chụp ra nhiều ảnh (cùng "ten" trong buoc_goc): lệnh máy chủ đồng ý có thể nằm ở ảnh trước của cùng lượt chụp
    ok_groups = {(d.get("buoc_goc") or {}).get("ten") for d in r.shots.values()
                 if d and re.search(r"(POST|PUT|PATCH|DELETE) \S+ 2\d\d", " ".join(str(x) for x in d.get("phan_hoi", []) or []))}
    for name, d in r.shots.items():
        if not d:
            continue
        steps = [str(x) for x in d.get("cac_buoc_truoc_do", []) or []]
        resp = " ".join(str(x) for x in d.get("phan_hoi", []) or [])
        posted = re.search(r"(POST|PUT|PATCH|DELETE) \S+ 2\d\d", resp)
        if posted and not login:
            login = name
        acts = [i for i, x in enumerate(steps) if x.startswith("bấm") or x.startswith("nhấn phím")]
        in_ok = posted or (d.get("buoc_goc") or {}).get("ten") in ok_groups
        if in_ok and acts and any(x.startswith("mở") for x in steps[acts[0] + 1:]) and not reload_:
            reload_ = name
        if any(x.startswith("bấm") and LOGOUT.search(x) for x in steps) and not logout:
            logout = name
    is_login = bool(re.search(r"đăng nhập|login|sign.?in", r.feature + " " + " ".join(headings(r.report, "h1")), re.I))
    need = [("máy chủ đồng ý (2xx)", login), ("mở lại trang sau đó", reload_)] + ([("đăng xuất", logout)] if is_login else [])
    s.add("C5", "Luồng chính chạy thật từ đầu tới cuối có ảnh" + (" (Đăng nhập: thành công → tải lại → đăng xuất)" if is_login else ""),
          all(v for _, v in need), "; ".join(f"{k}: {v or 'KHÔNG CÓ ẢNH'}" for k, v in need))


def check_d(r, s):
    imgs = re.findall(r"<img\b[^>]*\bsrc=\"([^\"]*)\"", r.report)
    not_embedded = [x[:60] for x in imgs if not x.startswith("data:")]
    bad, ok_shots = [], 0
    for ref in r.referenced:
        p = r.fdir / "screenshots" / ref
        d = r.shots.get(ref)
        if not p.exists():
            bad.append(f"{ref}: không có tệp ảnh")
        elif not d:
            bad.append(f"{ref}: không do máy chụp (thiếu tệp ghi)")
        elif d.get("sha256_anh") != hashlib.sha256(p.read_bytes()).hexdigest():
            bad.append(f"{ref}: ảnh khác tệp ghi")
        else:
            ok_shots += 1
    s.add("D1", "Ảnh nhúng sẵn, do máy chụp, khớp tệp ghi", bool(r.referenced) and not not_embedded and not bad,
          f"{ok_shots}/{len(r.referenced)} ảnh hợp lệ" + (f"; ảnh không nhúng: {not_embedded[:3]}" if not_embedded else "") + (f"; {bad[:3]}" if bad else ""))

    chip = next((int(m.group(1)) for c in re.findall(r'<span class="chip"[^>]*>(.*?)</span>', r.report, re.S)
                 for m in [re.search(r"(\d+) ảnh", visible_text(c))] if m), None)
    s.add("D2", "Số ảnh ở đầu trang = số ảnh thật", chip is not None and chip == len(r.referenced),
          f"đầu trang ghi {chip if chip is not None else 'không có'}, báo cáo có {len(r.referenced)} ảnh")

    text = re.sub(r"<(script|style)\b.*?</\1>", " ", r.report, flags=re.S)
    # the machine-made "Bằng chứng từng ý" list quotes diagram labels, not screen text: those are checked by D7
    text = re.sub(r'<(\w+) class="bang-chung-so-do".*?</\1>', " ", text, flags=re.S)
    quotes = {norm(html.unescape(re.sub(r"<[^>]+>", "", q))) for q in re.findall(r"“([^”]{1,300})”", text)}
    quotes.discard("")
    tpl = r.repo / skill_file(r.repo, "feature-exploration-report/assets/report-template.src.html")
    if tpl.exists():   # fixed wording of the template ("Cách đọc" box) is not a claim about the screen
        tpl_text = norm(html.unescape(re.sub(r"<[^>]+>", " ", tpl.read_text(encoding="utf-8"))))
        quotes = {q for q in quotes if f"“{q}”" not in tpl_text}
    wrong = sorted(q for q in quotes if q not in r.screen and q.rstrip(".") not in r.screen)
    s.add("D3", "Câu trong “…” trùng chữ trên ảnh", not wrong and bool(r.shots),
          f"{len(quotes) - len(wrong)}/{len(quotes)} câu trùng" + (f"; không thấy trên ảnh nào: {['“%s”' % w[:70] for w in wrong[:5]]}" if wrong else ""))

    hits = []
    for label, p in (("báo cáo", r.report_path), ("SRS", r.srs_md), ("nhật ký", r.log_md)):
        if not p or not p.exists():
            continue
        body = visible_text(p.read_text(encoding="utf-8")) if p.suffix == ".html" else p.read_text(encoding="utf-8")
        for pat in PAGE_CODE:
            for m in re.finditer(pat, body, re.I):
                if m.group(0) not in r.screen:
                    hits.append(f"{label}: …{body[max(0, m.start() - 40):m.end() + 30].strip()}…")
    s.add("D4", "Không câu nào lấy từ mã trang", not hits, "không thấy" if not hits else f"{len(hits)} chỗ: " + " | ".join(hits[:3]))

    loading = [ref for ref in r.referenced if r.shots.get(ref) and LOADING.search(str(r.shots[ref].get("chu_hien", "")))]
    s.add("D5", "Không ảnh chụp lúc đang tải", not loading, "không có" if not loading else "ảnh còn chữ đang tải: " + ", ".join(loading))

    secrets = []
    env = r.repo / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition("=")
            v = v.strip().strip('"').strip("'")
            if k.strip().endswith("_PASSWORD") and len(v) >= 4:
                secrets.append((k.strip(), v))
    leaks = []
    for p in r.repo.rglob("*"):
        parts = p.relative_to(r.repo).parts
        if not p.is_file() or parts[0] in (".git", ".venv", ".env") or p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".pyc"):
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for k, v in secrets:
            if v in t:
                leaks.append(f"{p.relative_to(r.repo).as_posix()} (khóa {k})")
    s.add("D6", "Không mật khẩu trong tệp nào", bool(secrets) and not leaks,
          ("chưa có mật khẩu nào trong .env để dò" if not secrets else "không lọt" if not leaks else f"{len(leaks)} tệp: " + ", ".join(leaks[:4])))

    bad_items = []
    for f in sorted((r.fdir / "_src" / "so-do").glob("*.json")) if (r.fdir / "_src" / "so-do").exists() else []:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            bad_items.append(f"{f.name}: JSON hỏng")
            continue

        def walk(x, where):
            if isinstance(x, dict):
                is_item = any(k in x for k in ("ten", "nhan", "chu", "tu", "den")) and not any(k in x for k in ("loai", "tieu_de"))
                if is_item and "anh" not in x and not x.get("chua-thu"):
                    bad_items.append(f"{f.name}: {str(x.get('ten') or x.get('nhan') or x.get('chu') or x)[:50]}")
                for k, v in x.items():
                    if k not in ("he-thong", "lan"):   # system box and sequence lanes are frames, not claims
                        walk(v, where)
            elif isinstance(x, list):
                for v in x:
                    walk(v, where)
        walk(data, f.name)
    s.add("D7", "Mỗi ý sơ đồ trỏ ảnh hoặc ❓ chưa thử", not bad_items and (r.fdir / "_src" / "so-do").exists(),
          "đủ" if not bad_items else f"{len(bad_items)} ý thiếu: " + "; ".join(bad_items[:4]))


def check_e(r, s):
    found = []
    screen_words = set(re.findall(r"[\w-]+", r.screen.lower()))
    slugs = [x for x in (r.feature, r.project) if x.lower() not in screen_words]   # "login" có thể là chữ thật trên trang
    for pat in INTERNAL + [r"(?<![\w/#-])" + re.escape(x) + r"(?![\w/.-])" for x in slugs]:
        for m in re.finditer(pat, r.report_text):
            found.append(r.report_text[max(0, m.start() - 30):m.end() + 20])
    no_meaning = []
    for m in re.finditer(r"(?<![\d.,:/-])(\d{3})(?![\d.,%])", r.report_text):
        if m.group(1) not in STATUS:
            continue
        ctx = r.report_text[max(0, m.start() - 45):m.end() + 45]
        after, before = r.report_text[m.end():m.end() + 30], r.report_text[max(0, m.start() - 40):m.start()]
        explained = re.match(r"\s*:\s*\w", after) or (re.search(r"\w[^()]*\(\s*$", before) and re.match(r"\s*\)", after))
        if STATUS_CONTEXT.search(ctx) and not explained and not STATUS_MEANING.search(ctx):
            no_meaning.append(ctx.strip())
    s.add("E1", "Chữ người đọc không có đồ nội bộ; mã máy chủ có nghĩa", not found and not no_meaning,
          "sạch" if not found and not no_meaning else "; ".join(x for x in [
              (f"{len(found)} chỗ đồ nội bộ: " + " | ".join(f"…{x}…" for x in found[:3])) if found else "",
              (f"{len(no_meaning)} mã máy chủ không kèm nghĩa: " + " | ".join(f"…{x}…" for x in no_meaning[:3])) if no_meaning else ""] if x))
    s.add("E2", "Đọc mục 1 hiểu hệ thống; sơ đồ hiểu luồng; điểm mơ hồ đáng hỏi", None, "Sunny đọc báo cáo và chấm", who="Bạn")


def check_f(r, s, chat):
    if chat is None:
        s.add("F1", "Một link tới thẻ tính năng; nút được nhắc có thật", False, "không có câu trả lời cuối để chấm")
    else:
        links = re.findall(r"testing/" + re.escape(r.project) + r"/index\.html(#[\w-]*)?", chat)
        right = [l for l in links if l == f"#tn-{r.feature}"]
        idx_text = visible_text(r.index)
        named = set(re.findall(r"[Bb]ấm (?:nút |vào )?(?:\*\*|“|\")([^*”\"]{2,60})(?:\*\*|”|\")", chat))
        absent = sorted(n for n in named if n not in idx_text and n not in r.report_text)
        distinct = set(links)
        ok = len(distinct) == 1 and right and not absent
        s.add("F1", "Một link tới thẻ tính năng; nút được nhắc có thật", bool(ok),
              f"link tới trang tổng: {sorted(distinct) or 'không có'}" + (f"; nút không có trên trang: {absent}" if absent else f"; nút nhắc tới: {sorted(named) or 'không nhắc'}"))
    s.add("F2", "Câu đầu nói được gì, chưa được gì, có số", None, "Sunny đọc câu trả lời cuối và chấm", who="Bạn")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--feature", required=True)
    ap.add_argument("--chat")
    ap.add_argument("--pre")
    ap.add_argument("--json")
    ap.add_argument("--layout-only", action="store_true")
    a = ap.parse_args(argv)
    r = Run(Path(a.repo).resolve(), a.project, a.feature)
    s = Score()
    if a.pre:
        for row in json.loads(Path(a.pre).read_text(encoding="utf-8")):
            s.rows.append(row)
    chat = Path(a.chat).read_text(encoding="utf-8") if a.chat else None
    steps = [check_b, check_c] if a.layout_only else [check_b, check_c, check_d, check_e]
    for fn in steps:
        try:
            fn(r, s)
        except Exception as ex:  # noqa: BLE001  a crashing check is a failure, never a pass
            s.add(fn.__name__[-1].upper() + "?", f"bộ chấm {fn.__name__} hỏng", False, f"{type(ex).__name__}: {ex}")
    if not a.layout_only:
        try:
            check_f(r, s, chat)
        except Exception as ex:  # noqa: BLE001
            s.add("F?", "bộ chấm check_f hỏng", False, f"{type(ex).__name__}: {ex}")
    if a.layout_only:
        s.rows = [x for x in s.rows if x["ma"] in ("B1", "C1", "C2", "C3", "C4") or x["ma"].endswith("?")]
    order = {c: i for i, c in enumerate("A1 A2 B1 B2 B3 B4 C1 C2 C3 C4 C5 D1 D2 D3 D4 D5 D6 D7 E1 E2 F1 F2 G1 G2".split())}
    s.rows.sort(key=lambda x: order.get(x["ma"], 99))
    print("| Mã | Tiêu chí | Kết quả | Bằng chứng |\n|---|---|---|---|")
    for x in s.rows:
        print(f"| {x['ma']} | {x['tieu_chi']} | {x['ket_qua']} | {x['bang_chung'].replace('|', '¦')} |")
    machine = [x for x in s.rows if x["ai_cham"] == "Máy"]
    fails = [x["ma"] for x in machine if x["ket_qua"] != "Đạt"]
    print(f"\nKẾT QUẢ: {len(machine) - len(fails)}/{len(machine)} tiêu chí máy Đạt" + (f"; Không đạt: {', '.join(fails)}" if fails else ""))
    if a.json:
        Path(a.json).write_text(json.dumps({"rows": s.rows, "fails": fails}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
