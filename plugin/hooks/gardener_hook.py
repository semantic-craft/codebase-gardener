#!/usr/bin/env python3
"""Advisory PreToolUse only. No opinion is an empty stdout."""

import os
import sys

SHELL_TOOLS = ("run_command", "bash", "shell", "terminal", "exec_command", "shell_command")
# Shell quoting can split command tokens, but the tool/profile name must survive
# unless JSON escapes or UTF-16/32 encoding hide it.
MARKERS = (br"\u", b"\0", *(name.encode() for name in SHELL_TOOLS))


def command(event):
    call = event.get("toolCall")
    if call is not None:
        name = call.get("name") or call.get("toolName")
        fields = call.get("args") or call.get("arguments") or call.get("input")
    else:
        name = event.get("tool_name")
        fields = event.get("tool_input")

    profile = event.get("tool_profile") or {}
    if profile.get("name") == "shell":
        cmd = profile["input"]["command"]
        if not isinstance(fields, dict):
            fields = profile["input"]
    elif name in SHELL_TOOLS:
        cmd = next((fields[k] for k in ("CommandLine", "command", "cmd", "script") if fields.get(k)), None)
    else:
        return None, "."
    return cmd, fields.get("workdir", fields.get("Cwd", fields.get("cwd", ".")))


def target(tokens):
    import re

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
    cmd, workdir = command(event)
    if not isinstance(cmd, str) or not cmd or len(cmd) > 16384:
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
    import json
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from gardener_core.state import directory

    path = directory() / "state.json"
    repos = json.loads(path.read_bytes())["repos"] if path.exists() else []
    session = event.get("cwd", ".")
    if not all(isinstance(d, str) and 0 < len(d) <= 4096 for d in (session, workdir)):
        return False
    cwd = (Path(session) / workdir).resolve()
    if not cwd.is_dir():
        return False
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


def should_decode(payload):
    return len(payload) <= 262144 and (
        os.environ.get("CODEBASE_GARDENER_NO_FAST_HOOK") == "1"
        or any(marker in payload for marker in MARKERS)
    )


if __name__ == "__main__":
    try:
        payload = sys.stdin.buffer.read(262145)
        if should_decode(payload):
            import json

            # An extra call frame lowers the JSON nesting limit on Python 3.9.
            event = json.loads(payload)
            if deny(event):
                print(json.dumps({"decision": "deny", "reason": "Gardener changes require manual review."}))
    except Exception:  # noqa: BLE001 - 1.1.0 hooks must fail open
        sys.exit(0)
