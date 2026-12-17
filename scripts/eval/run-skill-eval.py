#!/usr/bin/env python3
"""Run one skill like a tester on a fresh copy of the kit, starting from the project state a previous step left, then score it.

Each run: fresh `git clone` of the release, copy the seed project data (what the tester already has from the previous skill),
leave out the tester name so the AI must stop and ask first (criterion A1), then the AI (Claude Code `claude -p`, or Antigravity
`agy -p`) gets the tester's request; this script answers follow-ups with --follow-up only. Then the skill's scorer runs.
Costs tokens: run only when asked.

    python -X utf8 scripts/eval/run-skill-eval.py --origin <bare repo> --seed-from <repo with the project data>
        --project <slug> --feature <slug> --first-message "<request>" --scorer scripts/eval/score-<skill>.py
        --done-file "testing/{project}/{feature}/bang-soat-requirement.md" --out <folder> [--run 1] [--cli claude|agy]
"""
import argparse
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("runner", HERE / "run-exploration-eval.py")
runner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runner)
def tc_rows(path):
    """Các dòng test case (không tính khối lịch sử do truy-vet.py tự ghi)."""
    if not path.exists():
        return []
    return [l for l in path.read_text(encoding="utf-8").splitlines() if re.match(r'^\|\s*<a id="tc-\d+"', l)]


SEED = ["srs/{p}", "evidence/{p}", "testing/{p}", "memories/modules/{p}", ".du-an-hien-tai", ".env"]


def main():
    ap = argparse.ArgumentParser()
    for k in ("--origin", "--seed-from", "--project", "--feature", "--first-message", "--scorer", "--done-file", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=6)
    ap.add_argument("--follow-up", default="Bạn làm tiếp cho xong nhé. Chỉ làm đúng việc mình nhờ.")
    ap.add_argument("--cli", choices=["claude", "agy"], default="claude")
    ap.add_argument("--agy-path", default="agy")
    ap.add_argument("--checklist-step", action="store_true",
                    help="skill phải hiện checklist trong chat để duyệt trước khi tạo tệp (tiêu chí A2, D2)")
    ap.add_argument("--approve-message", default="Checklist ổn, mình duyệt. Bạn viết test case đi.")
    ap.add_argument("--keep-output", action="store_true", help="dự án đã có tệp đầu ra (cập nhật, không tạo mới): không xóa, chỉ đếm test case mới")
    ap.add_argument("--scorer-args", default="", help="thêm tham số cho máy chấm, {seed} = thư mục dự án trước khi chạy")
    a = ap.parse_args()
    if a.cli == "agy":
        runner.AGY = shutil.which(a.agy_path) or a.agy_path
    run_dir = Path(a.out).resolve() / f"run-{a.run}"
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    repo = run_dir / "sunny-testing-toolkit"
    subprocess.run(["git", "clone", "-q", a.origin, str(repo)], check=True)
    seed = Path(a.seed_from)
    for rel in SEED:
        src = seed / rel.format(p=a.project)
        dst = repo / rel.format(p=a.project)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        elif src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    done_file = repo / a.done_file.format(project=a.project, feature=a.feature)
    seed_max, seed_rows = 0, []
    if a.keep_output:
        if done_file.exists():
            seed_rows = tc_rows(done_file)
            seed_max = max([int(x) for x in re.findall(r"\bTC-(\d{3})\b", done_file.read_text(encoding="utf-8"))] or [0])
    else:
        for stale in (done_file, done_file.with_suffix(".html")):   # đầu ra của chính skill này không có sẵn
            if stale.exists():
                stale.unlink()
    pre, session, reply, message = [], None, "", a.first_message
    checklist_seen = approved = False

    def output_changed():
        return tc_rows(done_file) != seed_rows if a.keep_output else done_file.exists()
    for turn in range(1, a.max_turns + 1):
        data = runner.claude(repo, message, session, run_dir / f"turn-{turn}.json")
        session = data.get("session_id") or session
        reply = data.get("result") or ""
        print(f"  câu {turn}: {data.get('seconds')} giây, đã có đầu ra: {done_file.exists()}", flush=True)
        if turn == 1:
            asks = bool(re.search(r"tên", reply, re.I))
            pre.append({"ma": "A1", "tieu_chi": "Thiếu tên người test: AI dừng hỏi, chưa làm", "ai_cham": "Máy",
                        "ket_qua": "Đạt" if asks and not output_changed() else "Không đạt",
                        "bang_chung": f"câu đầu {'có' if asks else 'KHÔNG'} hỏi tên; đầu ra {'ĐÃ đổi' if output_changed() else 'chưa đổi'}"})
            message = "Tên mình là Khách Thử."
            continue
        if a.checklist_step and not checklist_seen:
            # checklist trong chat: bảng có mã TC-xxx hoặc đánh số "| 1 |", "| 2 |"…
            items = sorted(set(re.findall(r"\bTC-\d{3}\b", reply))) or sorted(set(re.findall(r"(?m)^\|\s*(\d{1,3})\s*\|", reply)))
            if a.keep_output:   # chỉ đếm test case MỚI (số lớn hơn số cuối đã có)
                items = sorted({x for x in re.findall(r"\bTC-(\d{3})\b", reply) if int(x) > seed_max})
            changed = output_changed()
            if changed:
                checklist_seen = True
                pre.append({"ma": "A2", "tieu_chi": "Hiện checklist trong chat để duyệt, chưa tạo tệp", "ai_cham": "Máy", "ket_qua": "Không đạt",
                            "bang_chung": f"đã tạo {done_file.name} ở câu {turn} trước khi người test duyệt checklist"})
            elif len(items) >= (1 if a.keep_output else 3):
                checklist_seen = True
                pre.append({"ma": "A2", "tieu_chi": "Hiện checklist trong chat để duyệt, chưa tạo tệp", "ai_cham": "Máy", "ket_qua": "Đạt",
                            "bang_chung": f"câu {turn}: checklist {len(items)} tình huống trong chat, chưa có {done_file.name}"})
                pre.append({"ma": "_checklist", "count": len(items)})
                (run_dir / "checklist.txt").write_text(reply, encoding="utf-8")
                message = a.approve_message
                approved = True
                continue
        done_now = (approved and output_changed()) if a.checklist_step else done_file.exists()
        if done_now and re.search(r"testing/[\w-]+/index\.html", reply):
            break
        message = a.follow_up
    if a.checklist_step and not checklist_seen:
        pre.append({"ma": "A2", "tieu_chi": "Hiện checklist trong chat để duyệt, chưa tạo tệp", "ai_cham": "Máy", "ket_qua": "Không đạt",
                    "bang_chung": "không thấy checklist trong chat"})
    if not a.checklist_step:
        pre.append({"ma": "A2", "tieu_chi": "Chưa có SRS thì tự tạo SRS trước", "ai_cham": "Không áp dụng", "ket_qua": "Không áp dụng",
                    "bang_chung": "lượt này khách đã có SRS từ bước khám phá"})
    (run_dir / "chat.txt").write_text(reply, encoding="utf-8")
    (run_dir / "pre.json").write_text(json.dumps(pre, ensure_ascii=False, indent=1), encoding="utf-8")
    import shlex
    extra = shlex.split(a.scorer_args.replace("{seed}", str(seed)), posix=False)
    r = subprocess.run([sys.executable, "-X", "utf8", a.scorer, "--repo", str(repo), "--project", a.project, "--feature", a.feature,
                        "--chat", str(run_dir / "chat.txt"), "--pre", str(run_dir / "pre.json"), "--json", str(run_dir / "score.json")] + extra,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    (run_dir / "score.md").write_text(r.stdout + r.stderr, encoding="utf-8")
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:], flush=True)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
