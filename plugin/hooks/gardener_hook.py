#!/usr/bin/env python3
"""Advisory PreToolUse only. No opinion is an empty stdout."""

import json
import os
import re
import sys


def command(event):
    profile = event.get("tool_profile") or {}
    if profile.get("name") == "shell":
        return profile["input"]["command"]
    if event.get("tool_name") in {"run_command", "bash", "shell", "terminal", "exec_command"}:
        fields = event["tool_input"]
        return next((fields[k] for k in ("CommandLine", "command", "cmd", "script") if fields.get(k)), None)


def target(tokens):
    repo = None
    number = None
    args = iter(tokens)
    for token in args:
        if token in ("-R", "--repo"):
            repo = next(args)
        elif token.startswith("--repo="):
            repo = token[7:]
        elif token in ("--subject", "--body", "--body-file", "--match-head-commit", "-t", "-b", "-F"):
            next(args)
        elif token.isdecimal() and number is None:
            number = int(token)
        elif url := re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)/?", token):
            repo, number = url[1], int(url[2])
    return repo, number


def deny(event):
    cmd = command(event)
    if not cmd or len(cmd) > 16384:
        return False
    import shlex

    tokens = shlex.split(cmd)
    if tokens[:2] in (["gh", "-R"], ["gh", "--repo"]) and len(tokens) >= 5:
        tokens = ["gh", *tokens[3:], *tokens[1:3]]
    pr = tokens[:3] == ["gh", "pr", "merge"] or (tokens[:2] == ["gh", "pr"] and "--auto" in tokens)
    delete = tokens[:3] == ["gh", "repo", "delete"]
    push = tokens[:2] == ["git", "push"] and any(
        t in ("-f", "--force") or t.startswith(("--force-with-lease", "+")) for t in tokens[2:]
    )
    if not (pr or delete or push):
        return False
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from gardener_core.state import directory

    path = directory() / "state.json"
    repos = json.loads(path.read_bytes())["repos"] if path.exists() else []
    cwd = Path(event.get("cwd") or os.getcwd()).resolve()
    root = next((p for p in (cwd, *cwd.parents) if (p / ".git").exists()), None)
    local = next((r for r in repos if root and r.get("local_path") == str(root)), None)
    if pr:
        name, number = target(tokens[3:])
        selected = next((r for r in repos if r["repo_id"].lower() == name.lower()), None) if name else local
        if selected and any(item["number"] == number for item in selected["open_gardener_prs"]):
            return True
    # Read only the nearest repository, including Git's linked-worktree pointer.
    if not root:
        return False
    dot = root / ".git"
    if dot.is_file():
        dot = dot.parent / dot.read_text().strip().removeprefix("gitdir: ")
    if not (dot / "HEAD").read_bytes().startswith(b"ref: refs/heads/gardener/"):
        return False
    if push:
        defaults = {local["default_branch"]} if local else {"main", "master"}
        return any(
            ref.split(":")[-1].lstrip("+").removeprefix("refs/heads/") in defaults
            for ref in tokens[2:]
            if not ref.startswith("-")
        )
    return True


if __name__ == "__main__":
    try:
        payload = sys.stdin.buffer.read(262145)
        if len(payload) <= 262144 and deny(json.loads(payload)):
            print(json.dumps({"decision": "deny", "reason": "Gardener changes require manual review."}))
    except Exception:  # noqa: BLE001 - 1.1.0 hooks must fail open
        sys.exit(0)
