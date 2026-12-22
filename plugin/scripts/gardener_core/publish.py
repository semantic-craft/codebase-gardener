import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from . import worktree
from .commands import git, run
from .sanitize import SECRET
from .schedule import instant


class Denied(ValueError):
    """Only fixed diagnostic strings may leave this gate."""


def blocked(name):
    parts = Path(name.lower()).parts
    restricted = {
        ".github",
        ".git",
        ".gitmodules",
        ".gitlab",
        ".circleci",
        ".buildkite",
        ".azure",
        ".husky",
        "hooks",
        ".hooks",
        ".githooks",
        ".secrets",
        ".private_keys",
        "archive",
        ".travis.yml",
        "jenkinsfile",
        "azure-pipelines.yml",
        "bitbucket-pipelines.yml",
        ".pre-commit-config.yaml",
        "appveyor.yml",
        "cloudbuild.yaml",
        "ci",
    }
    return any(
        p in restricted
        or p.startswith((".env", ".gitlab-ci", "azure-pipelines", ".secrets."))
        or p.endswith((".key", ".pem"))
        for p in parts
    )


def audit(cwd, base, tip, args):
    parents = git(cwd, "show", "-s", "--format=%P", tip)
    if parents != base:
        raise Denied("require one commit on current base")
    diff = ("diff", "--no-ext-diff", "--no-textconv", "--no-renames", base, tip, "--")
    stats = git(cwd, *diff[:4], "--numstat", "-z", *diff[4:], raw=True).decode().split("\0")[:-1]
    if not 0 < len(stats) <= min(args.max_files, 5):
        raise Denied("file limit")
    lines = 0
    for stat in stats:
        added, deleted, name = stat.split("\t", 2)
        if blocked(name) or "-" in (added, deleted):
            raise Denied("blocked file")
        lines += int(added) + int(deleted)
        if lines > min(args.max_lines, 200):
            raise Denied("line limit")
        if name.lower().endswith("package.json"):
            scripts = []
            for rev in (base, tip):
                if git(cwd, "ls-tree", rev, "--", ":(literal)" + name):
                    scripts.append(json.loads(git(cwd, "show", rev + ":" + name)).get("scripts", {}))
                else:
                    scripts.append({})
            if scripts[0] != scripts[1]:
                raise Denied("blocked package scripts")
    patch = git(cwd, *diff, raw=True).decode()
    if re.search(r"^(?:new file mode|new mode) (?:120000|160000)", patch, re.MULTILINE):
        raise Denied("blocked link")
    if SECRET.search(patch) or SECRET.search(git(cwd, "show", "-s", "--format=%B", tip)):
        raise Denied("secret in changes")


def destination(src, name):
    url = git(src, "remote", "get-url", "--push", "origin")
    if Path(url).is_absolute() and Path(url).is_dir():
        return url  # Offline local bare remote.
    if not re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)" + re.escape(name) + r"(?:\.git)?",
        url,
        re.IGNORECASE,
    ):
        raise Denied("blocked remote")
    return f"https://github.com/{name}.git"


def publish(repo, args):
    branch = args.branch
    if (
        not re.fullmatch(r"gardener/\d{8}-[a-z0-9][a-z0-9-]{0,63}", branch)
        or branch == repo["default_branch"]
    ):
        raise Denied("blocked branch")
    if len(repo["open_gardener_prs"]) >= repo["max_open_prs"]:
        raise Denied("open PR limit")
    path = Path(args.body_file).expanduser()
    if blocked(str(path)) or blocked(str(path.resolve())) or not path.is_file():
        raise Denied("blocked body path")
    body = path.read_bytes()
    if SECRET.search(args.title) or SECRET.search(body.decode()):
        raise Denied("secret in PR")
    wt = worktree.checked(repo, args.worktree_path)
    if git(wt, "branch", "--show-current") != branch or git(wt, "status", "--porcelain"):
        raise Denied("blocked dirty or mismatched checkout")
    src = worktree.source(repo)
    base = git(src, "rev-parse", "refs/heads/" + repo["default_branch"])
    tip = git(wt, "rev-parse", "HEAD")
    # Never give the editing repository (including its Git config) the publish environment.
    with tempfile.TemporaryDirectory() as staging:
        git(staging, "init", "--bare", "--template=")
        git(staging, "fetch", "--no-tags", str(wt), tip)
        audit(staging, base, tip, args)
        if args.dry_run:
            return {"status": "audited", "head_sha": tip, "auto_merge": False}
        target = destination(src, repo["repo_id"])
        token = os.environ.get("GH_TOKEN") or None
        credentials = (
            ()
            if token or not shutil.which("with-secrets")
            else ("with-secrets", "--keys", "GH_TOKEN", "--")
        )
        is_https = target.startswith("https://")
        remote = credentials if is_https else ()
        remote_token = token if is_https else None
        transport = (
            *remote,
            "git",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "credential.helper=",
            "-c",
            "credential.helper=!gh auth git-credential",
        )
        ref = "refs/heads/" + repo["default_branch"]
        if (
            run(*transport, "ls-remote", "--refs", target, ref, cwd=staging, gh_token=remote_token)
            != base + "\t" + ref
        ):
            raise Denied("remote base drift")
        run(
            *transport,
            "push",
            "--no-follow-tags",
            target,
            tip + ":refs/heads/" + branch,
            cwd=staging,
            gh_token=remote_token,
        )
        url = run(
            *credentials,
            "gh",
            "pr",
            "create",
            "--draft",
            "--repo",
            repo["repo_id"],
            "--base",
            repo["default_branch"],
            "--head",
            branch,
            "--title",
            args.title,
            "--body-file",
            "-",
            body=body,
            cwd=staging,
            gh_token=token,
        )
    match = re.fullmatch(
        r"https://github\.com/" + re.escape(repo["repo_id"]) + r"/pull/([1-9]\d*)/?", url, re.IGNORECASE
    )
    if not match:
        raise Denied("invalid PR receipt")
    stamp = instant().isoformat()
    record = {
        "number": int(match[1]),
        "branch": branch,
        "category": branch.split("-", 1)[1],
        "created_at": stamp,
        "offered_head_sha": base,
    }
    repo["open_gardener_prs"].append(record)
    repo["watermark"]["last_pass_at"] = stamp
    return dict(record, status="draft", url=url, auto_merge=False)
