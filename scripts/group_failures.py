#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gom các ca không đạt của một lượt chạy thành bảng ngắn để AI đọc thay vì đọc từng ca (0 token cho phần gom).

    python -X utf8 scripts/group_failures.py                       # bộ smoke, lượt mới nhất của dự án hiện tại
    python -X utf8 scripts/group_failures.py --suite dang-nhap     # bộ test case của một tính năng
    python -X utf8 scripts/group_failures.py --suite all           # mọi bộ có trong run-results, mỗi bộ một bảng
    python -X utf8 scripts/group_failures.py --suite smoke --run 2 # lượt số 2 thay vì lượt mới nhất
    python -X utf8 scripts/group_failures.py --file <đường-dẫn.json> --reps 2   # file cùng khuôn (dữ liệu thử)

Đọc testing/<dự-án>/run-results/<bộ>.json (không ghi gì). Mỗi ca có status, actual, note, bug, blocked_by.
Gom bốn loại ca: Không đạt (cùng các ý kiểm tra sai), Không kết luận (cùng lý do), Đạt kèm ý phụ sai
(cùng ý phụ sai), Bị chặn (cùng bug gây chặn). Thông báo được chuẩn hóa trước khi so (bỏ số, ID, ngày giờ,
địa chỉ, đường dẫn, email; mã lỗi HTTP 3 chữ số giữ nguyên) và che chuỗi giống mật khẩu/token.

Nhóm chỉ để XẾP LOẠI, không loại ca nào: mỗi ca không Đạt nằm đúng một nhóm, cuối bảng có dòng đối chiếu.
Cùng thông báo chưa chắc cùng nguyên nhân: nhìn ca đại diện (--reps, mặc định 1) rồi mới quyết định số bug.
Mã thoát: 0 = ra bảng, 1 = đối chiếu lệch (lỗi script), 2 = không đọc được dữ liệu.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PASS = "Đạt"
PASS_MINOR = "Đạt kèm ý phụ sai"
FAIL = "Không đạt"
NO_VERDICT = "Không kết luận"
BLOCKED = "Bị chặn"
# Thứ tự in bảng; các trạng thái khác (Đạt, Chưa chạy…) chỉ đếm ở dòng tổng.
GROUPED = [FAIL, NO_VERDICT, BLOCKED, PASS_MINOR]

MAX_GROUP_NAME = 110
MAX_REP_TEXT = 320


# ---------- che dữ liệu nhạy cảm (áp cho cả chữ in ra) ----------
_SECRET_KV = re.compile(r"(?i)\b(mật khẩu|mat khau|password|passwd|pwd|token|secret|api[_-]?key)(\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|\S+)")
_BEARER = re.compile(r"(?i)\bbearer\s+[\w\-.~+/=]+")
_JWT = re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+")
_LONG_TOKEN = re.compile(r"(?<![\w-])(?=[A-Za-z0-9+/=_-]*\d)(?=[A-Za-z0-9+/=_-]*[a-z])(?=[A-Za-z0-9+/=_-]*[A-Z])[A-Za-z0-9+/=_-]{32,}(?![\w-])")
_EMAIL = re.compile(r"([\w.+-])[\w.+-]*@([\w-]+(?:\.[\w-]+)+)")


def redact(text):
    text = _SECRET_KV.sub(lambda m: f"{m.group(1)}{m.group(2)}<ẩn>", text)
    text = _BEARER.sub("Bearer <ẩn>", text)
    text = _JWT.sub("<ẩn>", text)
    text = _LONG_TOKEN.sub("<ẩn>", text)
    text = _EMAIL.sub(lambda m: f"{m.group(1)}***@{m.group(2)}", text)
    return text


# ---------- chuẩn hóa để so ----------
_HTTP = re.compile(r"(?i)\b(http|status|mã|code|lỗi)(\s*[:=]?\s*)(\d{3})\b")
_URL = re.compile(r"https?://[^\s\"')>\]]+")
_WIN_PATH = re.compile(r"\b[A-Za-z]:[\\/][^\s\"'<>|]+")
_NIX_PATH = re.compile(r"(?<![\w/])(?:/[\w.\-@%]+){2,}")
_UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
_HEX = re.compile(r"\b(?=[0-9a-fA-F]*\d)(?=[0-9a-fA-F]*[a-fA-F])[0-9a-fA-F]{8,}\b")
_CODE = re.compile(r"\b(?:BUG|TC|RG|ORD|ID)-?\d+\b", re.I)
_DATETIME = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?(?:Z|[+-]\d{2}:?\d{2})?\b")
_TIME = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_NUMBER = re.compile(r"\b\d+(?:[.,]\d+)*\b")
_MASKED_EMAIL = re.compile(r"[\w.+-]\*\*\*@[\w-]+(?:\.[\w-]+)+")
_SPACES = re.compile(r"\s+")


def normalize(text):
    """Chuẩn hóa để gom: đã che bí mật; bỏ phần đổi theo từng ca; giữ mã lỗi HTTP vì khác mã thường khác nguyên nhân."""
    t = _MASKED_EMAIL.sub("<email>", redact(text))
    t = _HTTP.sub(lambda m: f"{m.group(1)}{m.group(2)}<c{m.group(3)}>", t)
    t = _URL.sub("<url>", t)
    t = _WIN_PATH.sub("<path>", t)
    t = _NIX_PATH.sub("<path>", t)
    t = _UUID.sub("<id>", t)
    t = _HEX.sub("<id>", t)
    t = _CODE.sub("<mã>", t)
    t = _DATETIME.sub("<time>", t)
    t = _TIME.sub("<time>", t)
    t = _NUMBER.sub("<n>", t)
    t = re.sub(r"<c(\d{3})>", r"\1", t)
    return _SPACES.sub(" ", t).strip()


def clip(text, limit):
    text = _SPACES.sub(" ", text).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


# ---------- đọc dữ liệu ----------
def current_project():
    f = ROOT / ".du-an-hien-tai"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def smoke_labels(project):
    """Số thứ tự trong bảng smoke → 'tính-năng/TC-xxx' (đọc smoke-test.md); không đọc được thì để trống."""
    f = ROOT / "testing" / project / "smoke-test.md"
    out = {}
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|.*?\]\(([\w-]+)/test-case\.md#(tc-\d+)\)", line)
        if m:
            out[m.group(1)] = f"{m.group(2)}/{m.group(3).upper()}"
    return out


def case_label(suite, number, labels):
    if suite == "smoke":
        return labels.get(str(number), f"#{number}")
    return f"TC-{int(number):03d}" if str(number).isdigit() else str(number)


def failed_checks(case, minor_only=False):
    out = []
    for k in case.get("actual") or []:
        if not isinstance(k, dict) or k.get("passed", True):
            continue
        if minor_only and k.get("kind") != "minor":
            continue
        text = str(k.get("title", "")).strip()
        if k.get("note"):
            text += " — " + str(k["note"]).strip()
        out.append(text)
    return out


def message(case, status):
    """Thông báo dùng để gom + bản chữ gốc để hiện ở ca đại diện."""
    note = str(case.get("note") or "").strip()
    if status == BLOCKED:
        bugs = sorted(str(b) for b in (case.get("blocked_by") or []))
        return ("Bị chặn bởi " + ", ".join(bugs)) if bugs else (note or "(không ghi bug gây chặn)")
    if status == NO_VERDICT:
        return note or "; ".join(failed_checks(case)) or "(không ghi lý do)"
    texts = failed_checks(case, minor_only=(status == PASS_MINOR))
    if texts:
        return "; ".join(texts)
    return note or "(không ghi thông báo lỗi)"


def load_run(path, number):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    runs = data.get("runs") or []
    if not runs:
        raise ValueError("file không có lượt chạy nào")
    if number is None:
        return data, runs[-1]
    for r in runs:
        if r.get("number") == number:
            return data, r
    have = ", ".join(str(r.get("number")) for r in runs)
    raise ValueError(f"không có lượt số {number} (có: {have})")


# ---------- gom nhóm ----------
def group_run(suite, run, labels):
    results = run.get("results") or {}
    counts = {}
    groups = {}  # (status, key) → dict
    for number in sorted(results, key=lambda n: (0, int(n)) if str(n).isdigit() else (1, str(n))):
        case = results[number]
        status = case.get("status", "")
        counts[status] = counts.get(status, 0) + 1
        if status not in GROUPED:
            continue
        raw = message(case, status)
        # Ca bị chặn: gom theo đúng mã bug gây chặn (khác bug là khác nguyên nhân), không chuẩn hóa mã
        norm = raw if status == BLOCKED else normalize(raw)
        key = (status, norm.lower())
        g = groups.setdefault(key, {"status": status, "name": norm, "cases": [], "bugs": set(), "variants": set()})
        g["cases"].append((case_label(suite, number, labels), case, redact(raw)))
        g["bugs"].update(str(b) for b in (case.get("bug") or []))
        g["variants"].add(redact(raw))
    ordered = sorted(groups.values(), key=lambda g: (GROUPED.index(g["status"]), -len(g["cases"]), g["name"]))
    return counts, ordered


def evidence_hint(case, status):
    """Ảnh lỗi tô đỏ (-loi) nếu có; ca Không đạt không có ảnh lỗi thì ảnh đầu tiên; loại khác không gợi ý ảnh."""
    ev = [str(e) for e in ((case.get("evidence_error") or []) + (case.get("evidence") or []))]
    err = [e for e in ev if "-loi" in e]
    if err:
        return err[0]
    return ev[0] if ev and status == FAIL else ""


def print_table(suite, data, run, counts, groups, reps):
    total = sum(counts.values())
    summary = ", ".join(f"{n} {s}" for s, n in sorted(counts.items(), key=lambda x: -x[1]))
    print(f"## Gom lỗi: {data.get('project', '?')} / {suite} / lượt {run.get('number')} (build: {run.get('build') or '?'}, {run.get('timestamp', '?')})")
    print(f"Tổng {total} ca: {summary}.")
    if not groups:
        print("Không có ca nào ở trạng thái Không đạt, Không kết luận, Bị chặn hay Đạt kèm ý phụ sai: không có gì để gom.")
        return 0
    print()
    print("| # | Loại | Nhóm lỗi (đã chuẩn hóa) | Số ca | Mã các ca | Ca đại diện | Bug đã gắn |")
    print("|---|---|---|---|---|---|---|")
    grouped_total = 0
    for i, g in enumerate(groups, 1):
        grouped_total += len(g["cases"])
        codes = ", ".join(c[0] for c in g["cases"])
        rep = g["cases"][0][0]
        bugs = ", ".join(sorted(g["bugs"])) or "—"
        name = clip(g["name"], MAX_GROUP_NAME).replace("|", "\\|")
        extra = f" ({len(g['variants'])} bản chữ gốc khác nhau)" if len(g["variants"]) > 1 else ""
        print(f"| {i} | {g['status']} | {name}{extra} | {len(g['cases'])} | {codes} | {rep} | {bugs} |")
    print()
    print("Ca đại diện (chữ gốc, đã che email và chuỗi giống mật khẩu/token; gửi kèm khi tạo bug):")
    for i, g in enumerate(groups, 1):
        for code, case, raw in g["cases"][:reps]:
            ev = evidence_hint(case, g["status"])
            print(f"- Nhóm {i} · {code}: {clip(raw, MAX_REP_TEXT)}" + (f" [ảnh: {ev}]" if ev else ""))
    need = sum(counts.get(s, 0) for s in GROUPED)
    ok = grouped_total == need
    print()
    print(f"Đối chiếu: {grouped_total} ca nằm trong {len(groups)} nhóm / {need} ca không Đạt hoàn toàn: " + ("khớp, không ca nào bị bỏ sót." if ok else "LỆCH, không dùng bảng này."))
    print("Lưu ý: cùng thông báo chưa chắc cùng nguyên nhân; mỗi nguyên nhân một bug, nên so ca đại diện trước khi gộp bug.")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="Gom ca không đạt của một lượt chạy thành bảng ngắn")
    ap.add_argument("--project", help="slug dự án (mặc định đọc .du-an-hien-tai)")
    ap.add_argument("--suite", default="smoke", help="smoke (mặc định), slug tính năng (dang-nhap…) hoặc all")
    ap.add_argument("--run", type=int, help="số thứ tự lượt (mặc định lượt mới nhất)")
    ap.add_argument("--reps", type=int, default=1, help="số ca đại diện mỗi nhóm (mặc định 1)")
    ap.add_argument("--file", help="đọc file kết quả cùng khuôn (dữ liệu thử), bỏ qua --project/--suite")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    targets = []  # (suite, path, labels)
    if args.file:
        p = Path(args.file)
        targets.append((p.stem, p, {}))
    else:
        project = args.project or current_project()
        folder = ROOT / "testing" / project / "run-results"
        if not project or not folder.is_dir():
            print(f"Không thấy thư mục kết quả của dự án '{project}' (testing/<dự-án>/run-results).", file=sys.stderr)
            return 2
        available = sorted(f.stem for f in folder.glob("*.json"))
        names = available if args.suite == "all" else [args.suite]
        for name in names:
            if name not in available:
                print(f"Không có bộ '{name}'. Có: {', '.join(available) or '(trống)'}.", file=sys.stderr)
                return 2
            targets.append((name, folder / f"{name}.json", smoke_labels(project) if name == "smoke" else {}))

    code = 0
    for n, (suite, path, labels) in enumerate(targets):
        try:
            data, run = load_run(path, args.run)
        except (OSError, ValueError, json.JSONDecodeError) as e:
            print(f"{suite}: không đọc được ({e}).", file=sys.stderr)
            code = max(code, 2)
            continue
        if n:
            print()
        counts, groups = group_run(suite, run, labels)
        code = max(code, print_table(suite, data, run, counts, groups, max(1, args.reps)))
    return code


if __name__ == "__main__":
    sys.exit(main())
