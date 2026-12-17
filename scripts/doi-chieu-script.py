#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Đối chiếu script tự động với test case: bước nào có "kết quả mong đợi" mà script chưa kiểm.

Dùng:
  python -X utf8 scripts/doi-chieu-script.py [--project <dự-án>] [--feature <tính-năng>] [--case TC-004]

Chỉ ĐỌC file (test-case.md và auto/tc-*.py), không mở trang, không chạy gì.
Cách đối chiếu:
- Cột "Kết quả mong đợi" chia theo "Bước N: …" (cách nhau bằng <br>); mỗi bước tách ý theo dấu ";".
- Script: mọi lời gọi `check_*` (check_text, check_main, check_status…); bước của ý kiểm đọc từ chữ "Bước N" trong tên ý.
Mọi điều dưới đây là LỖI (thoát mã 1; hook, commit, GitHub và run_tests đều chặn), không còn mục "chỉ nhắc":
- bước có mong đợi mà script không có ý kiểm nào ghi bước đó; số ý kiểm của bước ít hơn số ý mong đợi;
- ý kiểm không ghi "Bước N"; ý tự viết (check_main/check_minor) không ghi `expected=`/`seen=`;
- ý kiểm dùng giá trị cố định (`check_main("…", True)`): không phải điều thấy trên trang;
- kiểm "KHÔNG hiện" (`check_text(absent=True)`, `not ctx.has_text(…)`, so với danh sách rỗng `[]`): người dùng chốt
  2026-12-17 chỉ kiểm điều CÓ hiện; đổi sang điều có hiện thay thế, không có thì `ctx.manual_check(...)` (Kiểm tay);
- chờ theo số giây (wait_for_timeout, networkidle, sleep);
- dùng thẳng Playwright (`ctx.page`, `import playwright`, gọi `.click/.fill/.locator/.evaluate/.inner_text…` trên Locator):
  bỏ qua bước đợi trang của thư viện, không ghi mong đợi/thấy gì. Dùng hàm `ctx.*` (danh mục: scripts/danh-muc-ham.md).
Hàm dùng chung nhập từ tệp cùng thư mục (`from login_common import …`) cũng được soát.
Lệnh không biết ý kiểm có ĐÚNG nội dung mong đợi không (việc đó người duyệt xem, hoặc đọc "mong đợi / thấy gì"
trong kết quả chạy). Nó chỉ chặn chỗ hổng thấy được: bước bị bỏ quên, ý thiếu.
"""
import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

# "Bước N" (bản Việt) hoặc "Step N"/"Steps N to M" (dự án viết tài liệu tiếng Anh, ngon-ngu.json = {"tai_lieu": "en"})
STEP_RE = re.compile(r"(?:Bước|Steps?)\s+(\d+(?:\s*(?:,|và|and|-|–|đến(?:\s+bước)?|to(?:\s+step)?)\s*\d+)*)", re.I)
TIME_WAITS = ("wait_for_timeout", "networkidle", "time.sleep")
# Hàm của Playwright thô: gọi trên thứ không phải `ctx` (Locator, Page) là bỏ qua thư viện
RAW_METHODS = {"click", "dblclick", "fill", "type", "press", "press_sequentially", "check", "uncheck", "hover", "tap", "focus",
               "select_option", "set_input_files", "dispatch_event", "locator", "evaluate", "evaluate_all", "inner_text",
               "inner_html", "text_content", "input_value", "get_attribute", "is_visible", "is_hidden", "is_enabled",
               "is_disabled", "is_checked", "bring_to_front", "goto", "reload", "go_back", "go_forward", "wait_for",
               "wait_for_selector", "wait_for_load_state", "wait_for_url", "wait_for_function", "wait_for_timeout",
               "query_selector", "query_selector_all", "all_inner_texts", "all_text_contents", "nth",
               "get_by_role", "get_by_text", "get_by_label", "get_by_placeholder", "get_by_test_id", "screenshot"}
# Thao tác làm trang đổi (sau đó cần dấu hiệu dương trước khi kiểm "không hiện")
ACTIONS = {"click", "hover", "fill", "type_text", "press", "fill_date", "select", "choose_suggestion", "open_menu", "set_checked",
           "upload", "fill_form", "search", "sort_by", "next_page", "close_dialog", "goto", "open_route", "submit_login", "sign_in",
           "reload", "go_back", "blur"}
# Dấu hiệu dương: chữ/phần tử hiện, địa chỉ đổi, mã trả về
POSITIVE = {"check_texts", "check_visible", "check_status", "check_json", "check_header", "check_field_error", "check_seen",
            "wait_text", "has_text", "wait_url", "poll_until"}


def step_numbers(text):
    """'Bước 2, 3 và 4' → {2, 3, 4}; 'Bước 2-4' → {2, 3, 4}."""
    out = set()
    for m in STEP_RE.finditer(text):
        part = m.group(1)
        for a, b in re.findall(r"(\d+)\s*(?:-|–|đến(?:\s+bước)?|to(?:\s+step)?)\s*(\d+)", part, re.I):
            out.update(range(int(a), int(b) + 1))
        out.update(int(x) for x in re.findall(r"\d+", part))
    return out


def read_cases(md_file):
    """Bảng test case → {mã: cột Kết quả mong đợi}. Nhận cả bảng tiếng Anh ('| ID | … | Expected result |', dự án có
    ngon-ngu.json = {"tai_lieu": "en"}): tên cột đổi về tiếng Việt, "Step N" trong ô đổi thành "Bước N" (ngon_ngu)."""
    from test_automation import ngon_ngu
    lines = md_file.read_text(encoding="utf-8").splitlines()
    header = None
    cases = {}
    for line in lines:
        if not line.startswith("|"):
            if header and cases:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            names = ngon_ngu.tc_header(line)
            if names and names[0] == "Mã" and "Kết quả mong đợi" in names:
                header = names
            continue
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue
        code = re.search(r"TC-\d+", cells[0])
        if code and len(cells) >= len(header):
            cases[code.group(0)] = ngon_ngu.cell_vi(cells[header.index("Kết quả mong đợi")])
    return cases


def expected_by_step(text):
    """'Bước 5: a; b<br>Bước 6: c' → {5: ['a', 'b'], 6: ['c']}. Đoạn không ghi bước thì gộp vào bước trước."""
    out, last = {}, None
    for seg in re.split(r"<br\s*/?>", text):
        seg = seg.strip()
        if not seg:
            continue
        m = re.match(r"Bước\s+(?:[\d,\s\-–]|và|đến|bước)+:\s*(.*)", seg, re.I)
        steps = step_numbers(seg[:m.start(1)]) if m else set()
        body = m.group(1) if m else seg
        items = [x.strip(" .") for x in body.split(";") if x.strip(" .")]
        targets = steps or ({last} if last is not None else {0})
        for s in targets:
            out.setdefault(s, []).extend(items)
        if steps:
            last = max(steps)
    return out


def _strings(node):
    """Mọi chữ cố định trong một biểu thức (kể cả phần chữ của f-string)."""
    out = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append(sub.value)
    return out


def _local_helpers(py_file, tree):
    """Hàm dùng chung mà script nhập từ tệp cùng thư mục (`from login_common import kiem_o_form`) → {tên: FunctionDef, tệp}."""
    found = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mod = py_file.parent / (node.module.replace(".", "/") + ".py")
            if not mod.exists():
                continue
            mod_tree = ast.parse(mod.read_text(encoding="utf-8"))
            defs = {d.name: d for d in mod_tree.body if isinstance(d, ast.FunctionDef)}
            for alias in node.names:
                if alias.name in defs:
                    found[alias.asname or alias.name] = (defs[alias.name], mod, defs)
    return found


def _events(nodes, helpers, extra="", depth=0):
    """Các lời gọi theo thứ tự trong mã: ("check", tên, chữ, có expected/seen, dòng) và ("kind", loại, tên, dòng).
    Lời gọi hàm dùng chung được mở ra: ý kiểm bên trong mang thêm chữ của tham số (ví dụ "Bước 5") và dòng của lời gọi."""
    calls = sorted((n for root in nodes for n in ast.walk(root) if isinstance(n, ast.Call)),
                   key=lambda n: (n.lineno, n.col_offset))
    out = []
    for node in calls:
        line = node.lineno if depth == 0 else None
        if isinstance(node.func, ast.Name) and node.func.id in helpers and depth < 3:
            fn, _, defs = helpers[node.func.id]
            args = " ".join(t for a in node.args for t in _strings(a)) + " " + " ".join(t for k in node.keywords for t in _strings(k.value))
            inner = {name: (d, None, defs) for name, d in defs.items()}
            for ev in _events(fn.body, inner, extra + " " + args, depth + 1):
                out.append(ev if line is None else ev[:-1] + (line,))   # ý trong hàm dùng chung mang dòng của lời gọi
            continue
        if not isinstance(node.func, ast.Attribute):
            continue
        name = node.func.attr
        recv = node.func.value
        if (name in RAW_METHODS or (name == "count" and not node.args)) and not (isinstance(recv, ast.Name) and recv.id == "ctx"):
            out.append(("bad", f"gọi thẳng `.{name}(…)` của Playwright: bỏ qua bước đợi trang của thư viện; dùng hàm `ctx.*` "
                               "(tra scripts/danh-muc-ham.md)", line))
        if name in ("check_main", "check_minor") and node.args[1:2] and isinstance(node.args[1], ast.Constant):
            out.append(("bad", f"`{name}` với giá trị cố định `{node.args[1].value!r}`: ý kiểm phải là điều đọc từ trang", line))
        if name == "check_equal" and node.args[2:3] and isinstance(node.args[2], (ast.List, ast.Tuple)) and not node.args[2].elts:
            out.append(("bad", "so với danh sách rỗng `[]` là kiểm “KHÔNG có”: đổi sang điều CÓ hiện, không có thì ctx.check_manual", line))
        absent = name == "check_text" and any(k.arg == "absent" and isinstance(k.value, ast.Constant) and k.value.value
                                              for k in node.keywords)
        kind = ("absent" if absent else "positive" if name in POSITIVE or name == "check_text"
                else "action" if name in ACTIONS else None)
        if kind:
            out.append(("kind", kind, name, line))
        if absent:
            out.append(("bad", "`check_text(absent=True)` kiểm “KHÔNG hiện”: chỉ kiểm điều CÓ hiện (đổi sang điều có hiện thay thế, "
                               "không có thì ctx.check_manual)", line))
        if name.startswith("check_"):
            texts = [t for a in node.args for t in _strings(a)] + [t for k in node.keywords for t in _strings(k.value)]
            joined = (extra + " " + " ".join(texts)).strip()
            has_evidence = {k.arg for k in node.keywords} >= {"expected", "seen"}
            out.append(("check", name, joined, has_evidence, line))
    return out


def read_script(py_file):
    """Script → (danh sách ý kiểm [(tên hàm, các bước, chữ trong lời gọi, có expected/seen, dòng)], các chỗ chờ theo số giây,
    các dòng kiểm "KHÔNG hiện" chưa có dấu hiệu dương). Ý kiểm nằm trong hàm dùng chung (tệp cùng thư mục) cũng được tính."""
    src = py_file.read_text(encoding="utf-8")
    tree = ast.parse(src)
    helpers = _local_helpers(py_file, tree)
    events = _events([tree], helpers)
    checks = [(name, step_numbers(text), text[:80], ev, line) for _, name, text, ev, line in (e for e in events if e[0] == "check")]
    waits = [(f"dòng {i}", line.strip()[:80]) for i, line in enumerate(src.splitlines(), 1)
             if any(w in line for w in TIME_WAITS) and not line.strip().startswith("#")]
    used = {}
    for fn, mod, _ in helpers.values():
        used[(mod, fn.name)] = fn
    for (mod, name), fn in used.items():
        lines = mod.read_text(encoding="utf-8").splitlines()[fn.lineno - 1:fn.end_lineno]
        for i, line in enumerate(lines, fn.lineno):
            if any(w in line for w in TIME_WAITS) and not line.strip().startswith("#"):
                waits.append((f"{mod.name} dòng {i}", line.strip()[:80]))
    bad = [(line, text) for kind, text, line in (e for e in events if e[0] == "bad")]
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "page" and isinstance(node.value, ast.Name) and node.value.id == "ctx":
            bad.append((node.lineno, "dùng thẳng `ctx.page` (trang Playwright thô): bỏ qua bước đợi trang; dùng hàm `ctx.*`"))
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            if any(n.startswith("playwright") for n in names):
                bad.append((node.lineno, "nhập thẳng thư viện playwright: script chỉ dùng `ctx`"))
        if (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) and isinstance(node.operand, ast.Call)
                and isinstance(node.operand.func, ast.Attribute) and node.operand.func.attr in ("has_text", "wait_text", "has_button")):
            bad.append((node.lineno, f"`not ctx.{node.operand.func.attr}(…)` là kiểm “KHÔNG hiện”: đổi sang điều CÓ hiện, "
                                     "không có thì ctx.check_manual"))
    for fn, mod, _ in helpers.values():   # hàm dùng chung: soát cả tệp chung
        mt = ast.parse(mod.read_text(encoding="utf-8"))
        for node in ast.walk(mt):
            if isinstance(node, ast.Attribute) and node.attr == "page" and isinstance(node.value, ast.Name) and node.value.id == "ctx":
                bad.append((f"{mod.name} dòng {node.lineno}", "dùng thẳng `ctx.page`: dùng hàm `ctx.*`"))
        for ev in _events([mt], {}):
            if ev[0] == "bad":
                bad.append((f"{mod.name} dòng {ev[2]}", ev[1]))
    bad = list(dict.fromkeys(bad))
    unconfirmed, confirmed = [], True
    for ev in events:
        if ev[0] != "kind":
            continue
        _, kind, _, line = ev
        if kind == "action":
            confirmed = False
        elif kind == "positive":
            confirmed = True
        elif kind == "absent" and not confirmed:
            unconfirmed.append(line)
    return checks, waits, unconfirmed, bad


def compare(code, expected_text, py_file):
    """Trả danh sách lỗi (câu). Rỗng = script đạt quy tắc."""
    errors = []
    expected = expected_by_step(expected_text)
    checks, waits, unconfirmed, bad = read_script(py_file)
    per_step = {}
    for name, steps, text, has_evidence, line in checks:
        for s in steps or ({0} if 0 in expected else set()):   # test case không ghi bước: ý kiểm không cần ghi bước
            per_step[s] = per_step.get(s, 0) + 1
        if not steps and 0 not in expected:
            errors.append(f"dòng {line}: ý kiểm `{name}` không ghi “Bước N” trong tên ý, không gắn được với mong đợi nào")
        if name in ("check_main", "check_minor") and not has_evidence:
            errors.append(f"dòng {line}: `{name}` tự viết không ghi expected=/seen= (kết quả sẽ không nói mong đợi gì, thấy gì)")
    for step, items in sorted(expected.items()):
        label = f"Bước {step}" if step else "Mong đợi không ghi bước"
        n = per_step.get(step, 0)
        if n == 0:
            errors.append(f"{label}: test case mong đợi “{'; '.join(items)}” nhưng script không có ý kiểm nào ghi {label}")
        elif n < len(items):
            errors.append(f"{label}: test case có {len(items)} ý mong đợi ({'; '.join(items)}), script có {n} ý kiểm: "
                          "mỗi ý mong đợi cần một ý kiểm riêng")
    for line in unconfirmed:
        errors.append(f"dòng {line}: kiểm “KHÔNG hiện” ngay sau thao tác")
    for line, text in waits:
        errors.append(f"{line}: chờ theo số giây (`{text}`); thư viện đã tự đợi trang xử lý xong, nên bỏ")
    for line, text in bad:
        errors.append(f"{line if isinstance(line, str) else f'dòng {line}'}: {text}")
    return list(dict.fromkeys(errors))


def rule_errors(py_file):
    """Chỉ lỗi quy tắc viết (không cần test case): kiểm KHÔNG hiện, chờ theo số giây, dùng thẳng Playwright, giá trị cố định."""
    _, waits, _, bad = read_script(Path(py_file))
    out = [f"{line}: chờ theo số giây (`{text}`); thư viện đã tự đợi trang xử lý xong, nên bỏ" for line, text in waits]
    out += [f"{line if isinstance(line, str) else f'dòng {line}'}: {text}" for line, text in bad]
    return list(dict.fromkeys(out))


def check_file(py_file):
    """Dùng cho run_tests và hook: soát một script tc-*.py theo test-case.md cùng tính năng → danh sách lỗi."""
    py_file = Path(py_file)
    md = py_file.parent.parent / "test-case.md"
    code = py_file.stem.upper()
    if not md.exists():
        return [f"không có {md.name} cạnh thư mục auto/ để đối chiếu"]
    cases = read_cases(md)
    if code not in cases:
        return [f"{code} không có trong {md.name}"]
    if not cases[code].strip():   # test case chưa ghi mong đợi (bộ kiểm test case báo việc đó): chỉ soát quy tắc viết
        return rule_errors(py_file)
    return compare(code, cases[code], py_file)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Đối chiếu script tự động với test case")
    parser.add_argument("--project")
    parser.add_argument("--feature")
    parser.add_argument("--case", help="chỉ một mã, ví dụ TC-004")
    args = parser.parse_args(argv)
    from test_automation import config
    project = args.project or config.current_project()
    base = config.ROOT / "testing" / project
    features = [base / args.feature] if args.feature else sorted(p for p in base.iterdir() if (p / "test-case.md").exists())
    total_gaps = checked = 0
    for feature in features:
        md = feature / "test-case.md"
        if not md.exists():
            print(f"Không có {md.relative_to(config.ROOT)}")
            return 2
        cases = read_cases(md)
        for code, expected_text in cases.items():
            if args.case and code.upper() != args.case.upper():
                continue
            py = feature / "auto" / f"{code.lower()}.py"
            if not py.exists():
                continue
            checked += 1
            errors = compare(code, expected_text, py)
            if not errors:
                continue
            print(f"\n{feature.name}/{code} ({py.relative_to(config.ROOT).as_posix()})")
            for e in errors:
                print(f"  LỖI: {e}")
            total_gaps += len(errors)
    print(f"\nĐã đối chiếu {checked} script. LỖI: {total_gaps}.")
    if total_gaps:
        print("Script vi phạm quy tắc thì run_tests ra Không kết luận, hook và commit bị chặn. Sửa theo từng dòng rồi chạy lại lệnh này.")
    return 1 if total_gaps else 0

if __name__ == "__main__":
    sys.exit(main())
