#!/usr/bin/env python3
import json
import sys

from gardener_core import state
from gardener_core.schedule import DAYS, window


def parse(argv):
    import argparse

    class Parser(argparse.ArgumentParser):
        def error(self, message):
            from gardener_core.sanitize import SECRET

            super().error(SECRET.sub("[REDACTED]", message))

    parser = Parser(allow_abbrev=False)
    sub = parser.add_subparsers(dest="action", required=True)

    def command(name, required=""):
        p = sub.add_parser(name, allow_abbrev=False)
        for key in required.split():
            p.add_argument("--" + key, required=True)
        return p

    command("status").add_argument("--json", action="store_true")
    pause = command("pause").add_mutually_exclusive_group()
    pause.add_argument("--on", action="store_true")
    pause.add_argument("--off", action="store_true")
    p = command("setup-repo", "repo")
    p.add_argument("--local-path")
    p.add_argument("--default-branch")
    p.add_argument("--owner-login", dest="owner_logins", action="append")
    p.add_argument("--max-open-prs", type=int)
    p.add_argument("--cooldown-hours", type=int)
    p.add_argument("--remove", action="store_true")
    p = command("setup-schedule", "time timezone")
    p.add_argument("--weekday", choices=DAYS, required=True)
    p.add_argument("--catchup-hours", type=int, default=24)
    p = command("budget")
    p.add_argument("--tier-override", choices=("normal", "low", "dry-run"))
    p.add_argument("--background", action="store_true")
    p = command("watch-tick")
    p.add_argument("--now")
    for flag in ("dry-run", "no-dispatch", "json"):
        p.add_argument("--" + flag, action="store_true")
    command("reconcile").add_argument("--repo")
    p = command("record-rejection", "repo mechanism rationale")
    p.add_argument("--pr", type=int)
    p.add_argument("--author")
    p.add_argument("--scope", choices=("repo", "global"), default="repo")
    p = command("publish", "repo worktree-path branch title body-file")
    p.add_argument("--max-lines", type=int, default=200)
    p.add_argument("--max-files", type=int, default=5)
    p.add_argument("--dry-run", action="store_true")
    sub = command("worktree").add_subparsers(dest="operation", required=True)
    p = command("prepare", "repo slug")
    p.add_argument("--offered-sha")
    command("cleanup", "repo worktree-path")
    return parser.parse_args(argv)


def execute(s, args):
    action = args.action
    if action == "status":
        return s
    if action == "pause":
        s["paused"] = not args.off
        return {"paused": s["paused"]}
    if action == "setup-schedule":
        schedule = {
            "weekday": args.weekday,
            "local_time": args.time,
            "timezone": args.timezone,
            "catchup_hours": args.catchup_hours,
        }
        if any(s["schedule"].get(k) != v for k, v in schedule.items()):
            s["schedule"] = schedule
        s["schedule"].setdefault("last_window_id", None)
        return s["schedule"]
    if action == "watch-tick":
        key = None if s["paused"] or not s["repos"] else window(s["schedule"], args.now)
        if not key:
            return {"status": "paused" if s["paused"] else "idle", "llm_calls": 0, "offers": 0}
        from gardener_core.watch import tick

        return tick(s, args, key)
    from gardener_core import watch

    if action == "setup-repo":
        return watch.setup(s, args)
    if action == "budget":
        return watch.budget.probe(args.tier_override, args.background)
    if action == "reconcile":
        targets = [state.find(s, args.repo)] if args.repo else [r for r in s["repos"] if r["enabled"]]
        for target in targets:
            watch.reconcile(target)
        return {
            "reconciled": [
                {"repo_id": t["repo_id"], "open_gardener_prs": t["open_gardener_prs"]} for t in targets
            ]
        }
    repo = state.find(s, args.repo)
    if action == "record-rejection":
        author = watch.gh("api", "user")["login"]
        state.require(not args.author or args.author.lower() == author.lower())
        if not watch.trusted(repo, author):
            raise ValueError("unverified author")
        return watch.record(repo, args.mechanism, args.rationale, args.pr, args.scope, author)
    from gardener_core import publish, worktree

    if action == "worktree" and args.operation == "cleanup":
        return worktree.cleanup(repo, args.worktree_path)
    state.require(not s["paused"] and repo["enabled"])
    if action == "worktree":
        return worktree.prepare(repo, args)
    return publish.publish(repo, args)


def main(argv):
    if argv in (["watch-tick"], ["watch-tick", "--json"]):
        from types import SimpleNamespace

        args = SimpleNamespace(
            action="watch-tick", now=None, dry_run=False, no_dispatch=False, json=len(argv) > 1
        )
    else:
        args = parse(argv)
    heartbeat = args.action == "watch-tick"
    try:
        with state.edit(nonblocking=heartbeat) as s:
            from gardener_core import worktree

            worktree.reap(s)
            result = execute(s, args)
        if args.action == "publish" and not args.dry_run:
            import subprocess

            # Persist the PR receipt before cleanup, even if cleanup fails.
            try:
                worktree.cleanup(state.find(s, args.repo), args.worktree_path)
            except (OSError, ValueError, subprocess.SubprocessError):
                result["cleanup_pending"] = True
    except BlockingIOError:
        if not heartbeat:
            raise
        result = {"status": "busy", "llm_calls": 0, "offers": 0}
    if not heartbeat or args.json:
        print(json.dumps(result))


def entry(argv):
    try:
        main(argv)
        return 0
    except Exception as exc:  # noqa: BLE001 - never echo subprocess arguments
        # Do not echo external command arguments, diffs, PR bodies, or file names.
        from gardener_core.publish import Denied

        reason = (
            str(exc) if isinstance(exc, Denied) or str(exc) == "VOLUME_UNAVAILABLE" else type(exc).__name__
        )
        print(json.dumps({"error": reason}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(entry(sys.argv[1:]))
