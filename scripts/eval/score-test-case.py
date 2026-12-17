#!/usr/bin/env python3
"""Score one run of the test-case skill against the approved criteria
(.claude/skills/tao-checklist-test-case/references/acceptance-criteria.md). Mẫu chuẩn: 19 test case Đăng nhập ngày 20/11.

    python -X utf8 scripts/eval/score-test-case.py --repo <repo copy> --project <slug> --feature <slug>
        [--chat <AI's last answer>] [--pre <json from the runner>] [--checklist-count N] [--json <out.json>] [--layout-only]

--layout-only: B1, B2, B4, C1, D1, D3–D7, E1 (checks this scorer against the approved sample, which was already run).
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
HEAD = ["Mã", "Tình huống", "Ưu tiên", "Kỹ thuật", "Điều kiện trước", "Các bước", "Dữ liệu test", "Kết quả mong đợi",
        "Nguồn", "Kết quả thực tế", "Trạng thái", "Người viết", "Tự động hóa"]
SECTIONS = ["Câu hỏi cho BA", "Chưa đưa vào", "Ghi nhận riêng", "Tự kiểm", "Lịch sử thay đổi"]


class Score:
    def __init__(self):
        self.rows = []

    def add(self, code, name, ok, evidence, who="Máy"):
        self.rows.append({"ma": code, "tieu_chi": name, "ket_qua": ("Đạt" if ok else "Không đạt") if ok is not None else "Bạn chấm",
                          "bang_chung": evidence, "ai_cham": who})


def text_of(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def visible(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def skill_script(repo, rel):
    for base in (".claude/skills", ".agents/skills"):
        for root in (repo, KIT):
            if (root / base / rel).exists():
                return root / base / rel
    return KIT / ".claude/skills" / rel


def cells(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--repo", "--project", "--feature"):
        ap.add_argument(k, required=True)
    ap.add_argument("--chat")
    ap.add_argument("--pre")
    ap.add_argument("--checklist-count", type=int)
    ap.add_argument("--json")
    ap.add_argument("--layout-only", action="store_true")
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    tdir = repo / "testing" / a.project / a.feature
    tc_p, tv_p = tdir / "test-case.md", tdir / "truy-vet.md"
    srs = text_of(repo / "srs" / a.project / f"{a.feature}.md")
    tc = text_of(tc_p)
    s = Score()
    pre = json.loads(Path(a.pre).read_text(encoding="utf-8")) if a.pre else []
    for row in pre:
        if row.get("ma") == "_checklist":
            a.checklist_count = a.checklist_count if a.checklist_count is not None else row.get("count")
        else:
            s.rows.append(row)
    prefix = (re.findall(r"\b([A-Z]{2,8})-S\d{2}-AC\d{2}\b", srs) or ["?"])[0]
    unit_re = re.compile(rf"\b{prefix}-(?:S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})\b")
    units = sorted(set(unit_re.findall(srs)))
    lines = tc.splitlines()
    hi = next((i for i, l in enumerate(lines) if l.startswith("| Mã | Tình huống")), None)
    head = cells(lines[hi]) if hi is not None else []
    rows = [dict(zip(head, cells(l))) for l in lines[(hi or 0) + 2:] if hi is not None and re.match(r'^\|\s*<a id="tc-\d+"', l)]

    def guard(code, name, fn):
        try:
            fn()
        except Exception as ex:  # noqa: BLE001
            s.add(code, name, False, f"bộ chấm hỏng: {type(ex).__name__}: {ex}")

    def b():
        s.add("B1", "Có test-case.md và .html", tc_p.exists() and tc_p.with_suffix(".html").exists(),
              f"md: {'có' if tc_p.exists() else 'KHÔNG'}, html: {'có' if tc_p.with_suffix('.html').exists() else 'KHÔNG'}")
        s.add("B2", "Có truy vết (truy-vet.md và .html)", tv_p.exists() and tv_p.with_suffix(".html").exists(),
              f"md: {'có' if tv_p.exists() else 'KHÔNG'}, html: {'có' if tv_p.with_suffix('.html').exists() else 'KHÔNG'}")
        if not a.layout_only:
            idx = text_of(repo / "testing" / a.project / "index.html")
            card = re.search(r'id="tn-' + re.escape(a.feature) + r'">(.*?)<h4>Tiến độ', idx, re.S)
            labels = visible(card.group(1)) if card else ""
            miss = [x for x in ("Test case", "Truy vết") if x not in labels]
            s.add("B3", "Thẻ tính năng có nút Test case và Truy vết", bool(card) and not miss,
                  "không có thẻ" if not card else ("đủ" if not miss else "thiếu: " + ", ".join(miss)))
        r = subprocess.run([sys.executable, "-X", "utf8", str(skill_script(repo, "tao-checklist-test-case/scripts/kiem-tra-tc.py")),
                            "--test-case", str(tc_p), "--nguon", str(repo / "srs" / a.project / f"{a.feature}.md"),
                            "--ma", rf"{prefix}-(S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})", "--tien-to", prefix],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        errs = [l.strip() for l in out.splitlines() if l.strip().startswith("LỖI")]
        s.add("B4", "Bộ kiểm của skill (kiem-tra-tc.py) 0 lỗi", r.returncode == 0 and bool(last),
              (last[-1] if last else out[-200:]) + ("; " + " | ".join(e[:120] for e in errs[:2]) if errs else ""))

    def c():
        h2 = re.findall(r"^##\s+(.*)$", tc, re.M)
        miss = [x for x in SECTIONS if not any(x in h for h in h2)]
        s.add("C1", "Bảng đúng 13 cột; đủ các mục", head == HEAD and not miss,
              ("13 cột đúng" if head == HEAD else f"cột: {head}") + ("; đủ mục" if not miss else "; thiếu mục: " + ", ".join(miss)))

    def d():
        src_text = " ".join(r.get("Nguồn", "") for r in rows)
        covered = set(unit_re.findall(src_text)) | set(unit_re.findall(src_text.upper()))   # mã đủ, hoặc neo #login-s01-ac01
        covered |= {f"{prefix}-{m}" for m in re.findall(r"(?<![\w-])(S\d{2}-AC\d{2}|R\d{2}|M\d{2})(?![\w])", src_text)}   # mã ngắn S01-AC01
        sec = re.search(r"^##\s*Chưa đưa vào[^\n]*\n(.*?)(?=^##\s|\Z)", tc, re.S | re.M)
        waiting = set()
        for line in (sec.group(1).splitlines() if sec else []):
            if (re.search(r"\[câu\s+[ABC]\d{1,2}\]\([^)]*cau-hoi-cho-ba[^)]*#[abc]\d{1,2}\)", line)
                    and re.search(r"\]\([^)]*srs/[^)]*\.md#", line)):   # chờ BA: link câu hỏi + link SRS (Sunny chốt 2026-12-17)
                waiting |= set(unit_re.findall(line)) | set(unit_re.findall(line.upper()))
                waiting |= {f"{prefix}-{m}" for m in re.findall(r"(?<![\w-])(S\d{2}-AC\d{2}|R\d{2}|M\d{2})(?![\w])", line)}
        missing = [u for u in units if u not in covered and u not in waiting]
        n_wait = len([u for u in units if u not in covered and u in waiting])
        s.add("D1", f"Mọi đơn vị SRS có test case hoặc ghi chờ BA ({len(units)} đơn vị)", bool(rows) and bool(units) and not missing,
              f"{len(covered & set(units))} có test case, {n_wait} chờ BA có link câu hỏi + link SRS" + (f"; thiếu: {missing[:6]}" if missing else ""))
        if not a.layout_only:
            n = a.checklist_count
            s.add("D2", "Số test case bằng số tình huống trong checklist đã duyệt", n is not None and n == len(rows),
                  f"checklist trong chat: {n if n is not None else 'không thấy'}; test case: {len(rows)}")
        bad_src = [r.get("Mã", "")[-6:] for r in rows if not re.match(r"^(Có trong tài liệu|Suy luận)", r.get("Nguồn", "")) or "Giả định" in r.get("Nguồn", "")]
        s.add("D3", "Dòng nào cũng có nguồn Có trong tài liệu / Suy luận, không Giả định", bool(rows) and not bad_src,
              f"{len(rows)} dòng" + (f"; sai: {bad_src[:5]}" if bad_src else ""))
        bad_steps = [r.get("Mã", "")[-6:] for r in rows
                     if not re.search(r"\bmở\b.*(https?://|/)", re.split(r"<br>\s*3\.", r.get("Các bước", ""))[0], re.I) or re.search(r"\bnhư TC-\d+", r.get("Các bước", "") + r.get("Kết quả mong đợi", ""))]
        s.add("D4", "Tự đứng được: mở địa chỉ ngay ở bước đầu (bước 1–2), không 'như TC-xxx'", bool(rows) and not bad_steps,
              "đủ" if not bad_steps else f"{len(bad_steps)} ca: {bad_steps[:5]}")
        srs_flat = re.sub(r"\s+", " ", srs)
        wrong = sorted({q for r in rows for q in re.findall(r"`([^`]{2,120})`", r.get("Kết quả mong đợi", ""))
                        if re.sub(r"\s+", " ", q) not in srs_flat})
        s.add("D5", "Chữ trên màn hình trong kết quả mong đợi trùng chữ trong SRS", bool(rows) and not wrong,
              "trùng hết" if not wrong else f"{len(wrong)} chữ không có trong SRS: {wrong[:4]}")
        need = sorted({r.get("Mã", "")[-6:] for r in rows if "CẦN XÁC NHẬN" in " ".join(r.values())})
        ba = tc.split("## Câu hỏi cho BA", 1)[-1].split("\n## ", 1)[0] if "## Câu hỏi cho BA" in tc else ""
        orphan = [x for x in need if x not in ba]
        s.add("D6", "CẦN XÁC NHẬN có câu tương ứng ở mục Câu hỏi cho BA", not orphan,
              f"{len(need)} ca CẦN XÁC NHẬN" + (f"; thiếu câu hỏi cho: {orphan}" if orphan else ""))
        secrets = []
        env = repo / ".env"
        for line in text_of(env).splitlines():
            k, _, v = line.partition("=")
            v = v.strip().strip('"').strip("'")
            if k.strip().endswith("_PASSWORD") and len(v) >= 4 and v in tc:
                secrets.append(k.strip())
        s.add("D7", "Không mật khẩu trong test case", not secrets, "không lọt" if not secrets else "lọt: " + ", ".join(secrets))
        if not a.layout_only:
            ran = [r.get("Mã", "")[-6:] for r in rows if r.get("Trạng thái", "") != "Chưa chạy"]
            s.add("D8", "Test case mới đều Chưa chạy", bool(rows) and not ran, "đúng" if not ran else f"đã ghi kết quả: {ran[:5]}")

    def e():
        bad = [r.get("Mã", "")[-6:] for r in rows if " khi " not in f" {r.get('Tình huống', '')} "]
        s.add("E1", "Tên tình huống dạng '<hệ thống làm gì> khi <người dùng làm gì>'", bool(rows) and not bad,
              "đủ" if not bad else f"{len(bad)} ca: {bad[:5]}")
        if not a.layout_only:
            s.add("E2", "Đọc là chạy được, không phải hỏi lại", None, "Sunny đọc test case", who="Bạn")

    def f():
        chat = Path(a.chat).read_text(encoding="utf-8") if a.chat else None
        if chat is None:
            s.add("F1", "Một link tới thẻ tính năng; nút được nhắc có thật", False, "không có câu trả lời cuối")
        else:
            links = set(re.findall(r"testing/" + re.escape(a.project) + r"/index\.html(#[\w-]*)?", chat))
            idx = visible(text_of(repo / "testing" / a.project / "index.html"))
            named = set(re.findall(r"[Bb]ấm (?:nút |vào )?(?:\*\*|“|\")([^*”\"]{2,60})(?:\*\*|”|\")", chat))
            absent = sorted(n for n in named if n not in idx)
            s.add("F1", "Một link tới thẻ tính năng; nút được nhắc có thật", links == {f"#tn-{a.feature}"} and not absent,
                  f"link: {sorted(links) or 'không có'}" + (f"; nút không có: {absent}" if absent else ""))
        s.add("F2", "Câu đầu nói được gì, chưa được gì, có số", None, "Sunny đọc câu trả lời cuối", who="Bạn")

    for code, name, fn in (("B?", "đầu ra", b), ("C?", "bố cục", c), ("D?", "đúng là đúng", d), ("E?", "dễ hiểu", e)) + (
            () if a.layout_only else (("F?", "câu trả lời", f),)):
        guard(code, name, fn)
    order = {k: i for i, k in enumerate("A1 A2 B1 B2 B3 B4 C1 D1 D2 D3 D4 D5 D6 D7 D8 E1 E2 F1 F2".split())}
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
