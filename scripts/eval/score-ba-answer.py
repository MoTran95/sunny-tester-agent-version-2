#!/usr/bin/env python3
"""Score the "BA đã trả lời" chain (Sunny duyệt 2026-12-17): record answers → update SRS + history → checklist in chat →
test cases for answered points → traceability history. Compares the project before (--seed) and after (--repo).

    python -X utf8 scripts/eval/score-ba-answer.py --repo <after> --seed <before> --project <slug> --feature <slug>
        --answered A1,A2 --ba-text <file with the BA answers the tester pasted> [--chat …] [--pre …] [--json …]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
Q_LINK = re.compile(r"\[câu\s+([ABC]\d{1,2})\]\([^)]*cau-hoi-cho-ba[^)]*#[abc]\d{1,2}\)")
Q_TEXT = re.compile(r"câu\s+([ABC]\d{1,2}(?:\s*,\s*[ABC]\d{1,2})*)")


class Score:
    def __init__(self):
        self.rows = []

    def add(self, code, name, ok, evidence, who="Máy"):
        self.rows.append({"ma": code, "tieu_chi": name, "ket_qua": ("Đạt" if ok else "Không đạt") if ok is not None else "Bạn chấm",
                          "bang_chung": evidence, "ai_cham": who})


def text_of(p):
    return p.read_text(encoding="utf-8") if p.exists() else ""


def skill_script(repo, rel):
    for base in (".claude/skills", ".agents/skills"):
        for root in (repo, KIT):
            if (root / base / rel).exists():
                return root / base / rel
    return KIT / ".claude/skills" / rel


def run(args, cwd=None):
    r = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def waiting_lines(tc):
    sec = re.search(r"^##\s*Chưa đưa vào[^\n]*\n(.*?)(?=^##\s|\Z)", tc, re.S | re.M)
    out = []
    for line in (sec.group(1).splitlines() if sec else []):
        refs = set(Q_LINK.findall(line))
        for m in Q_TEXT.findall(line):
            refs |= set(re.findall(r"[ABC]\d{1,2}", m))
        if refs:
            out.append((line, refs))
    return out


def codes_in(text, prefix):
    full = set(re.findall(rf"\b{prefix}-(?:S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})\b", text)) | set(
        re.findall(rf"\b{prefix}-(?:S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})\b", text.upper()))
    full |= {f"{prefix}-{m}" for m in re.findall(r"(?<![\w-])(S\d{2}-AC\d{2}|R\d{2}|M\d{2})(?![\w])", text)}
    return full


def tc_rows(tc):
    lines = tc.splitlines()
    hi = next((i for i, l in enumerate(lines) if l.startswith("| Mã | Tình huống")), None)
    if hi is None:
        return []
    head = [c.strip() for c in lines[hi].strip().split("|")[1:-1]]
    return [dict(zip(head, [c.strip() for c in re.split(r"(?<!\\)\|", l.strip())[1:-1]])) for l in lines[hi + 2:]
            if re.match(r'^\|\s*<a id="tc-\d+"', l)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("--repo", "--seed", "--project", "--feature", "--answered", "--ba-text"):
        ap.add_argument(k, required=True)
    ap.add_argument("--chat")
    ap.add_argument("--pre")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    repo, seed = Path(a.repo).resolve(), Path(a.seed).resolve()
    rel_t, rel_s = Path("testing") / a.project / a.feature, Path("srs") / a.project / f"{a.feature}.md"
    answered = set(x.strip() for x in a.answered.split(","))
    ba_text = Path(a.ba_text).read_text(encoding="utf-8")
    srs0, srs1 = text_of(seed / rel_s), text_of(repo / rel_s)
    bs1 = text_of(repo / rel_t / "bang-soat-requirement.md")
    bs0 = text_of(seed / rel_t / "bang-soat-requirement.md")
    ch1 = text_of(repo / rel_t / "cau-hoi-cho-ba.md")
    tc0, tc1 = text_of(seed / rel_t / "test-case.md"), text_of(repo / rel_t / "test-case.md")
    prefix = (re.findall(r"\b([A-Z]{2,8})-S\d{2}-AC\d{2}\b", srs1 or srs0) or ["?"])[0]
    s = Score()
    pre = json.loads(Path(a.pre).read_text(encoding="utf-8")) if a.pre else []
    checklist_new = None
    for row in pre:
        if row.get("ma") == "_checklist":
            checklist_new = row.get("count")
        elif row.get("ma") == "A2":
            s.rows.append(dict(row, ma="G3", tieu_chi="Hiện checklist test case mới trong chat, duyệt rồi mới viết"))
        else:
            s.rows.append(row)

    def guard(code, name, fn):
        try:
            fn()
        except Exception as ex:  # noqa: BLE001
            s.add(code, name, False, f"bộ chấm hỏng: {type(ex).__name__}: {ex}")

    def g1():
        tl0 = set(re.findall(r"^\|\s*(?:<a id=\"tl-\d+\"></a>)?(TL-\d+)\s*\|", bs0, re.M))
        tl_rows = {m.group(1): m.group(0) for m in re.finditer(r"^\|\s*(?:<a id=\"tl-\d+\"></a>)?(TL-\d+)\s*\|.*$", bs1, re.M)}
        new_tl = {k: v for k, v in tl_rows.items() if k not in tl0}
        covered = {q for q in answered if any(re.search(rf"\b{q}\b", v) for v in new_tl.values())}
        blocks_ok = [q for q in answered if re.search(rf'<a id="{q.lower()}"></a>.*?(?=<a id="|\Z)', ch1, re.S)
                     and "trả lời" in re.search(rf'<a id="{q.lower()}"></a>(.*?)(?=<a id="|\Z)', ch1, re.S).group(1).lower()]
        code, out = run([skill_script(repo, "phan-tich-requirement/scripts/kiem-tra.py"), "--nguon", repo / rel_s, "--bang-soat",
                         repo / rel_t / "bang-soat-requirement.md", "--cau-hoi", repo / rel_t / "cau-hoi-cho-ba.md",
                         "--ma", rf"{prefix}-(S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})"])
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        ok = covered == answered and set(blocks_ok) == answered and code == 0
        s.add("G1", "Có TL-xx cho mỗi câu đã trả lời; file câu hỏi có câu trả lời; kiem-tra.py 0 lỗi", ok,
              f"TL mới: {sorted(new_tl)} phủ {sorted(covered)}/{sorted(answered)}; câu hỏi có câu trả lời: {sorted(blocks_ok)}; "
              + (last[-1] if last else out[-150:]))

    def g2():
        hist = re.search(r"^##[^\n]*Lịch sử[^\n]*\n(.*?)(?=^##\s|\Z)", srs1, re.S | re.M)
        hist0 = re.search(r"^##[^\n]*Lịch sử[^\n]*\n(.*?)(?=^##\s|\Z)", srs0, re.S | re.M)
        new_hist = [l for l in (hist.group(1).splitlines() if hist else []) if l.startswith("|") and l not in (hist0.group(1) if hist0 else "")]
        hist_tl = [l for l in new_hist if re.search(r"TL-\d+", l)]
        waited = set()
        for line, refs in waiting_lines(tc0):
            if refs & answered:
                waited |= codes_in(line, prefix)
        touched = [c for c in waited if re.search(rf"^\|[^\n]*{re.escape(c)}[^\n]*TL-\d+", srs1, re.M | re.I)]
        code, out = run([skill_script(repo, "srs-from-website/scripts/check-srs.py"), repo / rel_s], cwd=repo)
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        ok = srs1 != srs0 and bool(hist_tl) and code == 0 and bool(touched)
        s.add("G2", "SRS sửa theo câu trả lời, ghi TL-xx, có dòng Lịch sử mới; check-srs 0 lỗi", ok,
              f"SRS {'đã đổi' if srs1 != srs0 else 'KHÔNG đổi'}; lịch sử mới có TL: {len(hist_tl)}; mã chờ BA đã ghi TL trong SRS: "
              f"{sorted(touched)}/{sorted(waited)}; " + (last[-1] if last else out[-150:]))

    def g4_g5_g6():
        rows0, rows1 = tc_rows(tc0), tc_rows(tc1)
        ids0 = {re.sub(r"<[^>]+>", "", r.get("Mã", "")) for r in rows0}
        new = [r for r in rows1 if re.sub(r"<[^>]+>", "", r.get("Mã", "")) not in ids0]
        src_new = " ".join(r.get("Nguồn", "") for r in rows1)
        must, keep = set(), []
        for line, refs in waiting_lines(tc0):
            if refs <= answered:
                must |= codes_in(line, prefix)
            elif not (refs & answered) or True:
                keep.append((line, refs))
        now_wait = waiting_lines(tc1)
        still_listed = {c for line, _ in now_wait for c in codes_in(line, prefix)}
        no_tc = sorted(c for c in must if c not in codes_in(src_new, prefix))
        left = sorted(c for c in must if c in still_listed)
        s.add("G4", "Điểm vừa được trả lời có test case và đã bỏ khỏi 'Chưa đưa vào'", bool(must) and not no_tc and not left,
              f"mã phải có test case: {sorted(must)}" + (f"; chưa có test case: {no_tc}" if no_tc else "") + (f"; vẫn còn ở Chưa đưa vào: {left}" if left else ""))
        expect_wait = {c for line, refs in keep if not refs <= answered for c in codes_in(line, prefix)}
        missing_wait = sorted(c for c in expect_wait if c not in still_listed and c not in codes_in(src_new, prefix))
        unlinked = [l[:60] for l, _ in now_wait if not (Q_LINK.search(l) and re.search(r"\]\([^)]*srs/[^)]*\.md#", l))]
        s.add("G5", "Câu chưa trả lời vẫn ở 'Chưa đưa vào', có link SRS + link câu hỏi", not missing_wait and not unlinked,
              f"{len(now_wait)} dòng còn chờ" + (f"; mất dấu: {missing_wait}" if missing_wait else "") + (f"; thiếu link: {unlinked[:2]}" if unlinked else ""))
        code, out = run([skill_script(repo, "tao-checklist-test-case/scripts/kiem-tra-tc.py"), "--test-case", repo / rel_t / "test-case.md",
                         "--nguon", repo / rel_s, "--ma", rf"{prefix}-(S\d{{2}}-AC\d{{2}}|R\d{{2}}|M\d{{2}})", "--tien-to", prefix])
        last = [l for l in out.splitlines() if l.startswith("Kết quả")]
        ok = code == 0 and checklist_new is not None and checklist_new == len(new)
        s.add("G6", "Số test case mới bằng số trong checklist đã duyệt; kiem-tra-tc.py 0 lỗi", ok,
              f"checklist mới: {checklist_new}; test case mới: {len(new)} ({', '.join(re.sub(r'<[^>]+>', '', r.get('Mã', '')) for r in new)}); "
              + (last[-1] if last else out[-150:]))

    def g7():
        tv0, tv1 = text_of(seed / rel_t / "truy-vet.md"), text_of(repo / rel_t / "truy-vet.md")
        hist_rows = lambda t: [l for l in t.splitlines() if re.match(r"^\|\s*\d{4}-\d{2}-\d{2}", l)]
        new_rows = [l for l in hist_rows(tv1) if l not in hist_rows(tv0)]
        code, out = run([repo / "scripts" / "truy-vet.py", "kiem", a.project, a.feature], cwd=repo)
        s.add("G7", "Truy vết có dòng lịch sử mới; truy-vet kiem không còn việc", bool(new_rows) and code == 0,
              f"dòng lịch sử mới: {len(new_rows)}; truy-vet kiem: {'sạch' if code == 0 else out.strip().splitlines()[-1][:150]}")

    def g8():
        old_lines = set(srs0.splitlines())
        added = [l for l in srs1.splitlines() if l.startswith("|") and l not in old_lines and not re.search(r"Lịch sử|^\|\s*\d{4}-\d{2}-\d{2}", l)]
        # Sunny chốt 2026-12-17: được ghi điều suy ra từ câu trả lời BA nếu nhãn nói rõ "suy ra … chưa thử"
        added = [l for l in added if not re.search(r"suy ra", l, re.I)]
        allowed = set(re.findall(r"\d+", ba_text + " " + srs0))
        strange = sorted({f"{n}" for l in added for n in re.findall(r"(?<![\w.-])\d+(?![\w-])", re.sub(rf"{prefix}-\S+|TL-\d+|#\S+", " ", l)) if n not in allowed})
        s.add("G8", "Nội dung mới trong SRS lấy từ câu trả lời BA, điều suy ra phải có nhãn 'suy ra' (không số lạ)", not strange,
              f"{len(added)} dòng SRS mới/sửa" + (f"; số không có trong câu trả lời BA: {strange[:6]}" if strange else ""))

    def g9():
        chat = Path(a.chat).read_text(encoding="utf-8") if a.chat else ""
        links = set(re.findall(r"testing/" + re.escape(a.project) + r"/index\.html(#[\w-]*)?", chat))
        new_ids = [re.sub(r"<[^>]+>", "", r.get("Mã", "")) for r in tc_rows(tc1) if re.sub(r"<[^>]+>", "", r.get("Mã", "")) not in
                   {re.sub(r"<[^>]+>", "", x.get("Mã", "")) for x in tc_rows(tc0)}]
        has_codes = bool(codes_in(chat, prefix))
        has_tc = all(t in chat for t in new_ids) if new_ids else False
        s.add("G9", "Câu trả lời cuối: link thẻ tính năng, nêu mã SRS đổi và test case mới", f"#tn-{a.feature}" in links and has_codes and has_tc,
              f"link: {sorted(links) or 'không có'}; nêu mã SRS: {'có' if has_codes else 'KHÔNG'}; nêu test case mới {new_ids}: {'có' if has_tc else 'KHÔNG'}")
        s.add("G10", "Chuỗi cập nhật rõ ràng", None, "Sunny đọc", who="Bạn")

    for code, name, fn in (("G1", "TL", g1), ("G2", "SRS", g2), ("G4", "test case", g4_g5_g6), ("G7", "truy vết", g7), ("G8", "không bịa", g8), ("G9", "chat", g9)):
        guard(code, name, fn)
    order = {k: i for i, k in enumerate("A1 G1 G2 G3 G4 G5 G6 G7 G8 G9 G10".split())}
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
