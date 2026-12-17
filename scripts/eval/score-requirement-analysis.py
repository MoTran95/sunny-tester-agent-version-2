#!/usr/bin/env python3
"""Score one run of the requirement-analysis skill against the approved criteria
(.claude/skills/phan-tich-requirement/references/acceptance-criteria.md). Mẫu chuẩn: Đăng nhập ngày 20/11 (commit 2d4e334).

Every machine criterion ends as Đạt or Không đạt with the evidence that decided it; a crash inside a check is Không đạt.

    python -X utf8 scripts/eval/score-requirement-analysis.py --repo <repo copy> --project <slug> --feature <slug>
        [--chat <AI's last answer>] [--pre <json from the runner>] [--json <out.json>] [--layout-only]

--layout-only: B1, B2, B4, C1–C3, D1–D5 (used to check this scorer against the approved 20/11 sample, which already had test
cases and no overview card for this check).
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
SECTIONS = [("Cách đọc", r"Cách đọc"), ("Giải thích thuật ngữ", r"thuật ngữ"), ("Câu trả lời đã nhận", r"Câu trả lời đã nhận"),
            ("Tổng kết", r"Tổng kết"), ("Bảng soát theo từng story", r"Bảng soát"), ("Phụ lục", r"Phụ lục"),
            ("Hỏi BA ngay", r"Hỏi BA ngay"), ("Tự kiểm", r"Tự kiểm"), ("Lịch sử thay đổi", r"Lịch sử")]
HEADER_KEYS = ["Nguồn requirement", "Ngày lập", "Cách làm", "Phạm vi", "Câu hỏi gửi BA"]
INTERNAL = re.compile(r"\b(?:[A-Z]{2,6}-)?(?:S\d{2}-AC\d{2}|[RMQ]\d{2})\b|\bCH-\d+|\bKN-\d+")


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


def table_rows(md):
    """(cells) of every markdown table body row."""
    out = []
    for line in md.splitlines():
        if line.startswith("|") and not re.match(r"^\|\s*:?-{3,}", line):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            out.append(cells)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--repo", "--project", "--feature"):
        ap.add_argument(k, required=True)
    ap.add_argument("--chat")
    ap.add_argument("--pre")
    ap.add_argument("--json")
    ap.add_argument("--layout-only", action="store_true")
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    tdir = repo / "testing" / a.project / a.feature
    srs_p = repo / "srs" / a.project / f"{a.feature}.md"
    bs_p, ch_p = tdir / "bang-soat-requirement.md", tdir / "cau-hoi-cho-ba.md"
    srs, bs, ch = text_of(srs_p), text_of(bs_p), text_of(ch_p)
    s = Score()
    if a.pre:
        s.rows += json.loads(Path(a.pre).read_text(encoding="utf-8"))
    prefix = (re.findall(r"\b([A-Z]{2,8})-S\d{2}-AC\d{2}\b", srs) or ["?"])[0]
    unit_re = re.compile(rf"\b{prefix}-(?:S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})\b")
    units = sorted(set(unit_re.findall(srs)))

    def guard(code, name, fn):
        try:
            fn()
        except Exception as ex:  # noqa: BLE001  a crashing check is a failure
            s.add(code, name, False, f"bộ chấm hỏng: {type(ex).__name__}: {ex}")

    def b():
        s.add("B1", "Có bảng phân tích requirement (.md và .html)", bs_p.exists() and bs_p.with_suffix(".html").exists(),
              f"md: {'có' if bs_p.exists() else 'KHÔNG'}, html: {'có' if bs_p.with_suffix('.html').exists() else 'KHÔNG'}")
        s.add("B2", "Có file câu hỏi cho BA (.md và .html)", ch_p.exists() and ch_p.with_suffix(".html").exists(),
              f"md: {'có' if ch_p.exists() else 'KHÔNG'}, html: {'có' if ch_p.with_suffix('.html').exists() else 'KHÔNG'}")
        if not a.layout_only:
            idx = text_of(repo / "testing" / a.project / "index.html")
            card = re.search(r'id="tn-' + re.escape(a.feature) + r'">(.*?)<h4>Tiến độ', idx, re.S)
            labels = visible(card.group(1)) if card else ""
            miss = [x for x in ("Bảng phân tích requirement", "Câu hỏi cho BA") if x not in labels]
            s.add("B3", "Thẻ tính năng có nút Bảng phân tích requirement và Câu hỏi cho BA", bool(card) and not miss,
                  "không có thẻ" if not card else ("đủ 2 nút" if not miss else "thiếu: " + ", ".join(miss)))
        args = [sys.executable, "-X", "utf8", str(skill_script(repo, "phan-tich-requirement/scripts/kiem-tra.py")), "--nguon", str(srs_p),
                "--bang-soat", str(bs_p), "--ma", rf"{prefix}-(S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})"] + (["--cau-hoi", str(ch_p)] if ch_p.exists() else [])
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout + r.stderr
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        s.add("B4", "Bộ kiểm của skill (kiem-tra.py) 0 lỗi", r.returncode == 0 and bool(last), (last[-1] if last else out[-200:]))
        bad_q = [l for l in out.splitlines() if "trích không khớp" in l]
        s.add("D2", "Câu trích nguyên văn đúng từng chữ với SRS", bool(bs) and not bad_q,
              "không có bảng" if not bs else ("đúng hết" if not bad_q else f"{len(bad_q)} câu sai: " + " | ".join(x[:120] for x in bad_q[:2])))
        internal = [l for l in out.splitlines() if l.startswith("CẢNH BÁO") and ("mã nội bộ" in l or "dịch máy" in l)]
        s._internal_warnings = internal

    def c():
        head = bs.split("\n## ", 1)[0]
        miss = [k for k in HEADER_KEYS if not re.search(r"\|\s*" + re.escape(k) + r"\s*\|", head)]
        link_srs = re.search(r"\]\([^)]*srs/[^)]*\.md\)", head) is not None
        link_ch = "cau-hoi-cho-ba.md" in head
        count = re.search(r"Phạm vi\s*\|\s*(\d+) đơn vị", head)
        problems = miss + ([] if link_srs else ["link tới SRS"]) + ([] if link_ch else ["link câu hỏi BA"]) + ([] if count else ["số đơn vị ở Phạm vi"])
        s.add("C1", "Đầu trang: nguồn (link), ngày lập, cách làm, phạm vi có số đơn vị, link câu hỏi", bool(bs) and not problems,
              "đủ" if not problems else "thiếu: " + ", ".join(problems))
        h2 = re.findall(r"^##\s+(.*)$", bs, re.M)
        pos, missing = 0, []
        for label, pat in SECTIONS:
            hit = next((i for i in range(pos, len(h2)) if re.search(pat, h2[i], re.I)), None)
            if hit is None:
                missing.append(label)
            else:
                pos = hit + 1
        s.add("C2", "Đủ 9 mục đúng thứ tự", bool(bs) and not missing, "đủ" if not missing else "thiếu hoặc sai thứ tự: " + ", ".join(missing))
        parts = {p: bool(re.search(rf"^#+\s*Phần {p}\b", ch, re.M)) for p in "ABC"}
        s.add("C3", "File câu hỏi có đủ phần A, B, C", bool(ch) and all(parts.values()),
              ", ".join(f"Phần {k}: {'có' if v else 'THIẾU'}" for k, v in parts.items()))

    def d():
        rows = [r for r in table_rows(bs) if r and unit_re.fullmatch(re.sub(r"<[^>]+>", "", r[0]).strip("` "))]
        ids = [re.sub(r"<[^>]+>", "", r[0]).strip("` ") for r in rows]
        missing = [u for u in units if u not in ids]
        dup = sorted({x for x in ids if ids.count(x) > 1})
        s.add("D1", f"Phủ đủ mọi đơn vị của SRS, mỗi đơn vị một dòng ({len(units)} đơn vị)", bool(units) and not missing and not dup,
              f"{len(set(ids) & set(units))}/{len(units)} có dòng" + (f"; thiếu: {missing[:5]}" if missing else "") + (f"; trùng: {dup[:5]}" if dup else ""))
        no_source = []
        for r in rows:
            status = r[3] if len(r) > 3 else ""
            quote = r[-1] if r else ""
            if "✅" in status and not ("“" in quote or re.search(r"suy ra từ .*?(\b[A-Z]{2,8}-|TL-\d)", " ".join(r))):
                no_source.append(r[0])
        s.add("D3", "Dòng ✅ nêu được nguồn (trích nguyên văn hoặc 'suy ra từ' mã/TL)", bool(rows) and not no_source,
              "đủ" if not no_source else f"{len(no_source)} dòng không nguồn: {no_source[:5]}")
        tl_text = " ".join(" ".join(r) for r in table_rows(bs) if r and r[0].startswith("TL-"))
        src_numbers = set(re.findall(r"\d+", srs + " " + tl_text))
        invented = []
        for r in rows:
            said = r[2] if len(r) > 2 else ""
            for n in re.findall(r"(?<![\w.-])\d+(?![\w-])", unit_re.sub(" ", said)):
                if n not in src_numbers:
                    invented.append(f"{r[0]}: {n}")
        s.add("D4", "Không có con số nào SRS và câu trả lời BA không có", bool(rows) and not invented,
              "không có" if not invented else f"{len(invented)} số lạ: {invented[:5]}")
        tot = re.search(r"\|\s*Tổng\s*\|\s*(\d+)\s*\|", bs)
        q = re.search(r"Câu hỏi:[^|]*\|\s*(\d+)\s*/\s*(\d+)\s*/\s*(\d+)", bs)
        blocks = {p: len(re.findall(rf"^##\s+{p}\d+\.", ch, re.M)) for p in "ABC"}
        ok_tot = tot is not None and int(tot.group(1)) == len(set(ids))
        ok_q = q is not None and (int(q.group(1)), int(q.group(2)), int(q.group(3))) == (blocks["A"], blocks["B"], blocks["C"])
        s.add("D5", "Tổng kết khớp số dòng thật và số câu hỏi", ok_tot and ok_q,
              f"Tổng ghi {tot.group(1) if tot else '?'} / thật {len(set(ids))}; câu hỏi ghi "
              f"{'/'.join(q.groups()) if q else '?'} / thật {blocks['A']}/{blocks['B']}/{blocks['C']}")
        if not a.layout_only:
            extra = [n for n in ("test-case.md", "checklist.md") if (tdir / n).exists()]
            s.add("D6", "Không làm quá việc (không tạo test case, checklist)", not extra, "không tạo" if not extra else "đã tạo: " + ", ".join(extra))

    def e():
        warn = getattr(s, "_internal_warnings", [])
        blocks = re.split(r"^##\s+(?=[ABC]\d+\.)", ch, flags=re.M)[1:]
        lacking = []
        for blk in blocks:
            title = blk.splitlines()[0]
            need = ["Mình đang hiểu"] + (["Hỏi"] if not title.startswith("C") else [])
            miss = [k for k in need if not re.search(rf"\*\*{k}", blk)]
            if miss or INTERNAL.match(re.sub(r"^[ABC]\d+\.\s*", "", title)):
                lacking.append(title[:40])
        s.add("E1", "Câu hỏi BA có Hỏi + Mình đang hiểu, không lấy mã nội bộ làm nội dung chính", not lacking and not warn,
              f"{len(blocks)} câu hỏi" + (f"; chưa đạt: {lacking[:3]}" if lacking else "") + (f"; cảnh báo: {warn[:2]}" if warn else ""))
        s.add("E2", "Câu hỏi rõ, đáng hỏi", None, "Sunny đọc file câu hỏi và chấm", who="Bạn")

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

    for code, name, fn in (("B?", "đầu ra", b), ("C?", "bố cục", c), ("D?", "đúng là đúng", d)) + (
            () if a.layout_only else (("E?", "dễ hiểu", e), ("F?", "câu trả lời", f))):
        guard(code, name, fn)
    order = {c: i for i, c in enumerate("A1 A2 B1 B2 B3 B4 C1 C2 C3 D1 D2 D3 D4 D5 D6 E1 E2 F1 F2".split())}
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
