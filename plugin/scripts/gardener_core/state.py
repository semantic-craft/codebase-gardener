import fcntl
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path

from . import volume

DEFAULT = {"weekday": "mon", "local_time": "09:00", "timezone": "Asia/Shanghai", "catchup_hours": 24}


def xdg():
    return Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state")


def directory():
    path = os.getenv("CODEBASE_GARDENER_STATE_DIR")
    if not path and not os.access(Path.home(), os.W_OK):
        path = os.getenv("PLUGIN_DATA")
    return Path(path or xdg() / "codebase-gardener").expanduser()


def require(condition):
    if not condition:
        raise ValueError("invalid state or arguments")


def validate(s):
    from .schedule import window

    require(type(s["schema_version"]) is int and s["schema_version"] == 1 and type(s["paused"]) is bool)
    require(s.keys() <= {"schema_version", "paused", "schedule", "watch_session", "repos"})
    schedule = s["schedule"]
    require(schedule.keys() <= DEFAULT.keys() | {"last_window_id"})
    require(re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", schedule["local_time"]))
    require(type(schedule["catchup_hours"]) is int and 1 <= schedule["catchup_hours"] <= 168)
    require(isinstance(schedule.get("last_window_id"), (str, type(None))))
    window(schedule)
    session = s.get("watch_session")
    if session is not None:
        require(
            session.keys() == {"conversation_id", "updated_at"}
            and all(isinstance(v, str) and v for v in session.values())
        )
    require(isinstance(s["repos"], list))
    seen = set()
    for repo in s["repos"]:
        require(
            repo.keys()
            <= {
                "repo_id",
                "default_branch",
                "enabled",
                "local_path",
                "charter_refs",
                "owner_logins",
                "branch_protected",
                "max_open_prs",
                "cooldown_hours",
                "watermark",
                "open_gardener_prs",
            }
        )
        name = repo["repo_id"]
        require(
            re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*/[A-Za-z0-9_.-]+", name)
            and name.lower() not in seen
            and name.split("/")[1] not in (".", "..")
        )
        seen.add(name.lower())
        require(type(repo["enabled"]) is bool and type(repo.get("branch_protected")) in (bool, type(None)))
        require(
            isinstance(repo["default_branch"], str)
            and repo["default_branch"]
            and not repo["default_branch"].startswith("-")
        )
        require(isinstance(repo.get("local_path"), (str, type(None))))
        for field in ("owner_logins", "charter_refs"):
            values = repo.get(field, [])
            require(isinstance(values, list) and all(isinstance(v, str) for v in values))
        require(type(repo["max_open_prs"]) is int and 1 <= repo["max_open_prs"] <= 5)
        require(type(repo["cooldown_hours"]) is int and 0 <= repo["cooldown_hours"] <= 720)
        for k, v in repo["watermark"].items():
            require(k in ("last_checked_at", "last_pass_at", "last_merged_pr", "last_head_sha"))
            require(v is None or type(v) is (int if k == "last_merged_pr" else str))
        require(isinstance(repo["open_gardener_prs"], list))
        for pr in repo["open_gardener_prs"]:
            require(pr.keys() <= {"number", "branch", "created_at", "category", "offered_head_sha"})
            require(type(pr["number"]) is int and pr["number"] > 0 and pr["branch"].startswith("gardener/"))
            require(
                isinstance(pr["created_at"], str)
                and isinstance(pr.get("category", ""), str)
                and isinstance(pr.get("offered_head_sha"), (str, type(None)))
            )


def find(s, name):
    for repo in s["repos"]:
        if repo["repo_id"].lower() == name.lower():
            return repo
    raise ValueError("unknown repository")


def load(path):
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        if path.is_symlink() or path.with_suffix(".json.bak").exists():
            raise ValueError("missing state")
        return {"schema_version": 1, "paused": False, "schedule": DEFAULT.copy(), "repos": []}
    try:
        s = json.loads(data)
        validate(s)
        return s
    except (ValueError, KeyError, AttributeError, TypeError) as exc:
        raise ValueError("corrupt state") from exc


def replace(path, data):
    import tempfile

    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


@contextmanager
def edit(nonblocking=False):
    root = volume.ensure(directory(), create=True)
    require(
        os.getenv("CODEBASE_GARDENER_ALLOW_CROSS_DEV") == "1"
        or os.stat(root).st_dev == os.stat(Path.home()).st_dev
    )
    # Lock the stable parent inode: replacing state.json changes its inode.
    fd = os.open(root, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0))
        path = root / "state.json"
        s = load(path)
        before = json.dumps(s)
        yield s
        if json.dumps(s) != before:
            validate(s)
            if path.exists():
                replace(path.with_suffix(".json.bak"), path.read_bytes())
            replace(path, (json.dumps(s, indent=2) + "\n").encode())
            os.fsync(fd)
    finally:
        os.close(fd)


def records():
    path = directory() / "rejections.jsonl"
    if path.exists():
        with path.open() as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            return [json.loads(line) for line in f]
    return []


def append(record):
    fd = os.open(
        directory() / "rejections.jsonl", os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(fd, "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(record) + "\n")
        f.flush()
        os.fsync(f.fileno())
