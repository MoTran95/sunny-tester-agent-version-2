#!/usr/bin/env python3
"""Turn scored runs (folders run-N with score.json) into one HTML page: one row per criterion, one column per run.

    python -X utf8 scripts/eval/report-eval.py --out <eval folder> [--title "..."]   → <eval folder>/ket-qua.html
"""
import argparse
import html
import json
from pathlib import Path

ORDER = "A1 A2 B1 B2 B3 B4 C1 C2 C3 C4 C5 D1 D2 D3 D4 D5 D6 D7 E1 E2 F1 F2".split()
CSS = """body{font-family:system-ui,Segoe UI,sans-serif;max-width:1200px;margin:24px auto;padding:0 16px;color:#2b2118;background:#fbf7f0}
h1{font-size:24px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #d9cfc0;padding:6px 8px;vertical-align:top}
th{background:#efe6d8;text-align:left}.dat{background:#e3f4e6;color:#1d6b33;font-weight:600}.khong{background:#fde7e4;color:#a12a1b;font-weight:600}
.ban{background:#fff6d6;color:#7a5a00;font-weight:600}.ev{color:#5b4c3c;font-size:12px;margin-top:4px}.tong{font-size:18px;margin:12px 0}
a{color:#b24a17}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="Kết quả chạy thử skill khám phá như máy khách")
    a = ap.parse_args()
    out = Path(a.out)
    runs = sorted((d for d in out.glob("run-*") if (d / "score.json").exists()), key=lambda d: int(d.name.split("-")[1]))
    data = {d.name: {r["ma"]: r for r in json.loads((d / "score.json").read_text(encoding="utf-8"))["rows"]} for d in runs}
    names = {}
    for rows in data.values():
        for k, r in rows.items():
            names.setdefault(k, r["tieu_chi"])
    head = "".join(f"<th>{html.escape(d.name)}</th>" for d in runs)
    body = []
    for code in ORDER:
        if code not in names:
            continue
        cells = []
        for d in runs:
            r = data[d.name].get(code)
            if not r:
                cells.append("<td>—</td>")
                continue
            cls = {"Đạt": "dat", "Không đạt": "khong"}.get(r["ket_qua"], "ban")
            cells.append(f'<td><span class="{cls}">{html.escape(r["ket_qua"])}</span><div class="ev">{html.escape(r["bang_chung"])}</div></td>')
        body.append(f"<tr><td><b>{code}</b></td><td>{html.escape(names[code])}</td>{''.join(cells)}</tr>")
    passed = [d.name for d in runs if all(r["ket_qua"] == "Đạt" for r in data[d.name].values() if r["ai_cham"] == "Máy")]
    links = " · ".join(
        f'<a href="{html.escape(p.relative_to(out).as_posix())}">{html.escape(d.name)}: báo cáo khám phá</a>'
        for d in runs for p in sorted(d.glob("sunny-testing-toolkit/evidence/*/features/*/*.html"))[:1] if p.name != "bao-cao.html")
    page = (f"<!doctype html><html lang=vi><meta charset=utf-8><title>{html.escape(a.title)}</title><style>{CSS}</style>"
            f"<h1>{html.escape(a.title)}</h1>"
            f'<p class="tong">G1 (ổn định): <b>{len(passed)}/{len(runs)}</b> lượt Đạt mọi tiêu chí máy → '
            f'<span class="{"dat" if runs and len(passed) == len(runs) else "khong"}">{"Đạt" if runs and len(passed) == len(runs) else "Không đạt"}</span></p>'
            f"<p>Mỗi lượt: bản sao trống của bản phát hành, Claude Code đóng vai AI, script đóng vai khách. Tiêu chí: "
            f"<code>.claude/skills/feature-exploration-report/references/acceptance-criteria.md</code>. Ô vàng là phần bạn chấm.</p>"
            f"<p>{links}</p><table><tr><th>Mã</th><th>Tiêu chí</th>{head}</tr>{''.join(body)}</table></html>")
    (out / "ket-qua.html").write_text(page, encoding="utf-8")
    print(f"Đã ghi {out / 'ket-qua.html'}: {len(passed)}/{len(runs)} lượt Đạt")


if __name__ == "__main__":
    main()
