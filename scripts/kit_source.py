#!/usr/bin/env python3
"""Where does this machine get new versions of the kit from? Used by repair-kit.py, check-ready.py and kiem-bang-chung-srs.py.

Why (2026-12-28): after the lesson on saving work to GitHub, the branch follows the tester's OWN repo and the kit's repo stays
under another remote name (`sunny-toolkit`). Asking "the repo this branch follows" (@{u}) then always answers "up to date",
while new versions of the kit wait in the other repo. So: look for the kit's repo by its address first.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT_REPO = "sunny-nhan-ra/sunny-testing-toolkit"
KIT_REMOTE = "sunny-toolkit"   # remote name the course gives to the kit's repo


def find(git, root=ROOT):
    """(remote, ref) to read new kit versions from, e.g. ("origin", "origin/main"); (None, None) = not linked to GitHub.
    `git` runs a git command in this repo and returns (exit code, output). Nothing is downloaded here."""
    code, followed = git("rev-parse", "--abbrev-ref", "@{u}")
    followed = followed.strip() if code == 0 else ""
    code, out = git("config", "--get-regexp", r"^remote\..*\.url$")
    urls = dict((k[len("remote."):-len(".url")], u) for k, _, u in (x.strip().partition(" ") for x in out.splitlines())) if code == 0 else {}
    kit = [n for n, u in urls.items() if re.search(rf"[/:]{re.escape(KIT_REPO)}(\.git)?/?$", u.strip(), re.I)]
    kit = kit or [n for n in urls if n == KIT_REMOTE]
    remote = followed.split("/", 1)[0]
    if not kit or remote in kit:   # the branch already follows the kit, or this is a copy that keeps the kit somewhere else
        return (remote, followed) if followed else (None, None)
    branch = "antigravity" if (Path(root) / ".agents" / "hooks.json").exists() else "main"
    return kit[0], f"{kit[0]}/{branch}"
