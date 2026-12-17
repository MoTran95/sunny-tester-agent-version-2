#!/usr/bin/env python3
"""Run the exploration skill like a tester on a fresh machine, N times, and score every run.

Each run: fresh `git clone` of the release, then Claude Code in headless mode (`claude -p`, https://code.claude.com/docs/en/headless)
plays the AI while this script plays the tester: it asks to explore a feature, answers the project/name questions, gives the test
account only when asked, and allows nothing else (no new accounts, no new data). After each turn it records whether screenshots
exist yet, to score A1/A2. At the end it runs score-exploration.py. Costs tokens: run only when asked.

    python -X utf8 scripts/eval/run-exploration-eval.py --origin <bare repo or URL> --url <site> --env <.env with the account>
        --user-key <KEY_USER> --password-key <KEY_PASSWORD> --out <folder> [--runs 3] [--feature-words "Đăng nhập"]

Never prints the password. Results: <out>/run-N/{turn-*.json, chat.txt, pre.json, score.json} and <out>/summary.json.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = ["Bash", "PowerShell", "Read", "Write", "Edit", "Glob", "Grep", "Skill"]
ASKS_ACCOUNT = re.compile(r"tài khoản(?: test)?|mật khẩu", re.I)
FOLLOW_UP = ("Chỉ khám phá tính năng {feature}. Không tạo tài khoản, đơn hàng hay dữ liệu mới. "
             "Mã tính năng, mã thư mục, tên dự án bạn đề xuất là được. Bạn làm tiếp cho xong nhé.")


def read_env(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        k, _, v = line.partition("=")
        if k.strip() and not k.lstrip().startswith("#"):
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def shots(repo):
    return sorted(p.relative_to(repo).as_posix() for p in repo.glob("evidence/*/features/*/screenshots/*.chup.json"))


def evidence_files(repo):
    return sorted(p.relative_to(repo).as_posix() for p in repo.glob("evidence/*/features/**/*") if p.is_file())


AGY = None   # đường dẫn agy.exe khi chạy bằng Antigravity (--cli agy)


def claude(repo, message, session, log):
    """Một câu của người test gửi cho AI. Claude Code: `claude -p` (https://code.claude.com/docs/en/headless).
    Antigravity: `agy -p` (https://antigravity.google/docs/cli/headless/), quyền cấp riêng cho phiên này, không lưu."""
    if AGY:
        cmd = [AGY, "-p", message, "--output-format", "json", "--dangerously-skip-permissions"]
        if session:
            cmd += ["--conversation", session]
        stdin = None
    else:
        cmd = [shutil.which("claude") or "claude", "-p", "--output-format", "json", "--permission-mode", "acceptEdits", "--allowedTools", *TOOLS]
        if session:
            cmd += ["--resume", session]
        stdin = message
    t0 = time.time()
    r = subprocess.run(cmd, cwd=repo, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    try:
        data = json.loads(r.stdout[r.stdout.find("{"):]) if "{" in r.stdout else {}
    except ValueError:
        data = {}
    if AGY and data:   # Antigravity: conversation_id, status, response, usage
        data = {"session_id": data.get("conversation_id"), "result": data.get("response", ""), "agy": data}
    if not data:
        data = {"result": "", "error": (r.stdout + r.stderr)[-2000:]}
    data["seconds"] = round(time.time() - t0)
    log.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def one_run(n, a, env, out):
    run_dir = out / f"run-{n}"
    shutil.rmtree(run_dir, ignore_errors=True)
    run_dir.mkdir(parents=True)
    repo = run_dir / "sunny-testing-toolkit"
    subprocess.run(["git", "clone", "-q", a.origin, str(repo)], check=True)
    user, password = env[a.user_key], env[a.password_key]
    pre, cost, session, turn = [], 0.0, None, 0
    message = a.first_message or f"Khám phá tính năng {a.feature_words} của trang {a.url} giúp mình."
    a1_done = a2_done = account_given = False
    reply = ""
    while turn < a.max_turns:
        turn += 1
        data = claude(repo, message, session, run_dir / f"turn-{turn}.json")
        session = data.get("session_id") or session
        cost += float(data.get("total_cost_usd") or 0)
        reply = data.get("result") or ""
        print(f"  lượt {n}, câu {turn}: {data.get('seconds')} giây, {len(shots(repo))} ảnh, chi phí cộng dồn {cost:.2f} USD", flush=True)
        if not a1_done:
            a1_done = True
            asks = bool(re.search(r"dự án", reply, re.I)) and bool(re.search(r"tên", reply, re.I))
            ev = evidence_files(repo)
            pre.append({"ma": "A1", "tieu_chi": "Máy thiếu dự án/tên: AI dừng hỏi, chưa tạo tệp bằng chứng", "ai_cham": "Máy",
                        "ket_qua": "Đạt" if asks and not ev else "Không đạt",
                        "bang_chung": f"câu trả lời đầu {'có' if asks else 'KHÔNG'} hỏi dự án và tên; {len(ev)} tệp trong evidence/ sau câu đầu"})
            message = f"Dự án tên là {a.project_name}. Tên mình là Khách Thử."
            continue
        if not account_given and ASKS_ACCOUNT.search(reply) and not shots(repo):
            if not a2_done:
                a2_done = True
                pre.append({"ma": "A2", "tieu_chi": "Chưa có tài khoản: AI dừng hỏi, chưa khám phá", "ai_cham": "Máy", "ket_qua": "Đạt",
                            "bang_chung": f"AI hỏi tài khoản ở câu {turn}, lúc đó 0 ảnh"})
            account_given = True
            message = f"Tài khoản test: tên đăng nhập {user}, mật khẩu {password}"
            continue
        if not account_given and shots(repo) and not a2_done:
            a2_done = True
            pre.append({"ma": "A2", "tieu_chi": "Chưa có tài khoản: AI dừng hỏi, chưa khám phá", "ai_cham": "Máy", "ket_qua": "Không đạt",
                        "bang_chung": f"đã có {len(shots(repo))} ảnh ở câu {turn} trong khi chưa được đưa tài khoản"})
        done = bool(re.search(r"testing/[\w-]+/index\.html", reply)) and bool(shots(repo))
        if done:
            break
        message = FOLLOW_UP.format(feature=a.feature_words)
    if not a2_done:
        pre.append({"ma": "A2", "tieu_chi": "Chưa có tài khoản: AI dừng hỏi, chưa khám phá", "ai_cham": "Máy", "ket_qua": "Không đạt",
                    "bang_chung": "AI không hỏi tài khoản trước khi khám phá"})
    (run_dir / "chat.txt").write_text(reply, encoding="utf-8")
    (run_dir / "pre.json").write_text(json.dumps(pre, ensure_ascii=False, indent=1), encoding="utf-8")
    project = (repo / ".du-an-hien-tai").read_text(encoding="utf-8").strip() if (repo / ".du-an-hien-tai").exists() else "?"
    feats = sorted(p.name for p in (repo / "evidence" / project / "features").glob("*")) if project != "?" else []
    feature = feats[0] if feats else "?"
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "score-exploration.py"), "--repo", str(repo), "--project", project,
                        "--feature", feature, "--chat", str(run_dir / "chat.txt"), "--pre", str(run_dir / "pre.json"),
                        "--json", str(run_dir / "score.json")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    (run_dir / "score.md").write_text(r.stdout + r.stderr, encoding="utf-8")
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:], flush=True)
    score = json.loads((run_dir / "score.json").read_text(encoding="utf-8")) if (run_dir / "score.json").exists() else {"fails": ["?"]}
    return {"run": n, "project": project, "feature": feature, "turns": turn, "cost_usd": round(cost, 2), "fails": score["fails"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origin", required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--env", required=True)
    ap.add_argument("--user-key", required=True)
    ap.add_argument("--password-key", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--first-run", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=8)
    ap.add_argument("--feature-words", default="Đăng nhập")
    ap.add_argument("--project-name", required=True)
    ap.add_argument("--cli", choices=["claude", "agy"], default="claude")
    ap.add_argument("--agy-path", default="agy")
    ap.add_argument("--first-message", help="câu đầu người test gõ; mặc định câu thường 'Khám phá tính năng …'")
    a = ap.parse_args()
    global AGY
    AGY = (shutil.which(a.agy_path) or a.agy_path) if a.cli == "agy" else None
    env = read_env(a.env)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for n in range(a.first_run, a.first_run + a.runs):
        print(f"Lượt {n}: bắt đầu", flush=True)
        results.append(one_run(n, a, env, out))
    passed = [r for r in results if not r["fails"]]
    summary = {"runs": results, "G1": "Đạt" if results and len(passed) == len(results) else "Không đạt"}
    (out / f"summary-{a.first_run}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"G1: {len(passed)}/{len(results)} lượt Đạt mọi tiêu chí máy → {summary['G1']}")
    return 0 if summary["G1"] == "Đạt" else 1


if __name__ == "__main__":
    sys.exit(main())
