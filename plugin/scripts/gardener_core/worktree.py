import os
import re
import time
from pathlib import Path

from . import state, volume


def root():
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache")
    return (
        Path(os.getenv("CODEBASE_GARDENER_WORKTREE_DIR") or cache / "codebase-gardener/worktrees")
        .expanduser()
        .resolve()
    )


def allowed(path):
    return not any(parent.resolve() in (path, *path.parents) for parent in (state.directory(), state.xdg()))


def source(repo):
    state.require(repo.get("local_path"))
    return volume.ensure(repo["local_path"])


def prefix(repo):
    return repo["repo_id"].replace("/", "+").lower() + "-"


def prepare(repo, args):
    import shutil
    import tempfile
    from datetime import date

    from .commands import git
    from .watch import SLUG

    state.require(re.fullmatch(SLUG, args.slug))
    src = source(repo)
    head = git(src, "rev-parse", "HEAD")
    if (args.offered_sha and head != args.offered_sha) or head != git(
        src, "rev-parse", "refs/heads/" + repo["default_branch"]
    ):
        return {"head_drifted": True, "head_sha": head}
    base = root()
    state.require(allowed(base))
    volume.ensure(base, create=True)
    branch = f"gardener/{date.today():%Y%m%d}-{args.slug}"
    state.require(branch != repo["default_branch"])
    folder = Path(tempfile.mkdtemp(dir=base, prefix=f"{prefix(repo)}{os.getpid()}-"))
    wt = folder / "edit"
    # A linked checkout of the source itself would share its remotes and credential helpers.
    try:
        git(folder, "init", "--bare", "--template=", "objects.git")
        store = folder / "objects.git"
        git(store, "fetch", "--no-tags", str(src), head + ":refs/gardener/base")
        git(store, "worktree", "add", "-b", branch, str(wt), head)
    except Exception:
        shutil.rmtree(folder)
        raise
    return {"worktree_path": str(wt), "branch": branch, "head_sha": head, "head_drifted": False}


def checked(repo, path):
    from .commands import git

    wt = Path(path).resolve()
    state.require(
        allowed(root())
        and wt.parent.parent == root()
        and wt.name == "edit"
        and re.fullmatch(re.escape(prefix(repo)) + r"[1-9]\d*-[\w-]{8}", wt.parent.name)
    )
    store = wt.parent / "objects.git"
    state.require(
        not store.is_symlink()
        and git(wt, "rev-parse", "--path-format=absolute", "--git-common-dir") == str(store)
    )
    return wt


def cleanup(repo, path, *, orphan=False):
    import shutil

    from .commands import git

    wt = checked(repo, path)
    store = wt.parent / "objects.git"
    if orphan:
        # A clean checkout can contain the only copy of an unpublished commit.
        if git(wt, "rev-list", "-1", "--all", "--reflog", "--not", "refs/gardener/base"):
            return
        if git(wt, "status", "--porcelain", "--ignored"):
            return
    git(store, "worktree", "remove", str(wt))
    git(store, "worktree", "prune")
    shutil.rmtree(store)
    wt.parent.rmdir()
    return {"removed": True}


def reap(s):
    base = root()
    if not base.is_dir() or not allowed(base):
        return
    import subprocess

    for folder in base.iterdir():
        match = re.fullmatch(r"(.+\+.+)-(\d+)-[\w-]{8}", folder.name)
        if not match or folder.is_symlink():
            continue
        wt = folder / "edit"
        try:
            if wt.is_symlink() or time.time() - wt.stat().st_mtime <= 86400:
                continue
            try:
                os.kill(int(match[2]), 0)
            except ProcessLookupError:
                cleanup(state.find(s, match[1].replace("+", "/")), wt, orphan=True)
        except (OSError, OverflowError, ValueError, subprocess.SubprocessError):
            continue  # Preserve dirty or unrecognized checkouts.
