import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "plugin/scripts/gardener.py"
HOOK = ROOT / "plugin/hooks/gardener_hook.py"
REPO = "garden/sample"
MON = "2030-01-07T09:00:00+00:00"


def git(cwd, *args):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, stderr=subprocess.PIPE).strip()


def pr(number=7, title="duplicate helpers", when="2030-01-06T10:00:00Z"):
    return {
        "number": number,
        "title": title,
        "body": "",
        "mergedAt": when,
        "files": [{"path": "helpers.py"}],
        "mergeCommit": {"oid": "a" * 40},
    }


def usage(hours=0.5, week=0.4):
    buckets = [
        {"window": window, "remaining_fraction": value, "reset_time": "2030-01-09T12:00:00Z"}
        for window, value in (("weekly", week), ("5h", hours))
    ]
    return {"command": {"data": {"groups": [{"buckets": buckets}]}}}


# Resolve the macOS developer tool once instead of invoking its launcher for every Git call.
GIT = (
    subprocess.check_output(["xcrun", "--find", "git"], text=True).strip()
    if sys.platform == "darwin"
    else None
)


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.store = self.home / "state"
        self.state = self.store / "state.json"
        self.log = self.home / "calls"
        self.tree = self.home / "trees"
        self.repo = self.home / "repo"
        self.remote = self.home / "origin.git"
        self.env = {
            "HOME": str(self.home),
            "PATH": str(self.home) + os.pathsep + os.environ["PATH"],
            "CODEBASE_GARDENER_STATE_DIR": str(self.store),
            "CODEBASE_GARDENER_WORKTREE_DIR": str(self.tree),
            "CODEBASE_GARDENER_AGY_BIN": str(self.home / "agy"),
            "CODEBASE_GARDENER_AGENTAPI_BIN": str(self.home / "agentapi"),
            "CODEBASE_GARDENER_ALLOW_CROSS_DEV": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.org",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.org",
            "GIT_ALLOW_PROTOCOL": "file",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        env = patch.dict(os.environ, self.env, clear=True)
        env.start()
        self.addCleanup(env.stop)
        if GIT:
            (self.home / "git").symlink_to(GIT)
        for name in ["gh", "agy", "agentapi", "with-secrets"]:
            (self.home / name).symlink_to(ROOT / "tests/stub.py")
        self.fixture("usage", usage())
        self.fixture("prs", [])

    def fixture(self, name, data):
        (self.home / (name + ".json")).write_text(json.dumps(data))

    def calls(self, program):
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return [a[1:] for a in map(json.loads, lines) if a[0] == program]

    def cli(self, *args, fail=False):
        from gardener import entry
        from stub import endpoint

        original = subprocess.run

        def transport(cmd, **kwargs):
            name = os.path.basename(cmd[0])
            if name not in ("gh", "agy", "agentapi"):
                return original(cmd, **kwargs)
            stdin_data = kwargs.get("input")
            stdin_text = stdin_data.decode() if isinstance(stdin_data, bytes) else (stdin_data or "")
            output = StringIO()
            try:
                with patch.object(sys, "stdin", StringIO(stdin_text)), redirect_stdout(output):
                    endpoint(name, list(cmd[1:]))
            except SystemExit as exc:
                raise subprocess.CalledProcessError(exc.code, cmd) from exc
            return subprocess.CompletedProcess(cmd, 0, stdout=output.getvalue().encode())

        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr), patch("subprocess.run", transport):
            try:
                code = entry(list(map(str, args)))
            except SystemExit as exc:
                code = exc.code
        self.assertEqual(bool(code), fail, stderr.getvalue())
        return stdout.getvalue() + stderr.getvalue() if fail else json.loads(stdout.getvalue())

    def subprocess_cli(self, *args, fail=False):
        result = subprocess.run(
            [sys.executable, str(CLI), *map(str, args)], check=False, capture_output=True, text=True
        )
        self.assertEqual(result.returncode != 0, fail, result)
        return result.stdout + result.stderr if fail else json.loads(result.stdout)

    def setup_repo(self):
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        git(self.repo, "init", "--bare", str(self.remote))
        self.commit(self.repo, "helpers.py", "def ratio(n, d):\n    return n / d\n")
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "push", "origin", "main")
        self.cli("setup-repo", "--repo", REPO, "--local-path", self.repo, "--owner-login", "alice")
        self.cli("setup-schedule", "--weekday", "mon", "--time", "09:00", "--timezone", "UTC")

    def commit(self, cwd, name, data):
        path = cwd / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data)
        git(cwd, "add", "-f", "--", name)
        git(cwd, "commit", "-m", "fixture")

    def prepare(self, slug="duplicate-helpers"):
        result = self.cli(
            "worktree",
            "prepare",
            "--repo",
            REPO,
            "--slug",
            slug,
            "--offered-sha",
            git(self.repo, "rev-parse", "HEAD"),
        )
        self.wt = Path(result["worktree_path"])
        self.branch = result["branch"]
        self.body = self.home / "body"
        self.body.write_text("Verified with real code.")

    def publish(self, *options, fail=False):
        return self.cli(
            "publish",
            "--repo",
            REPO,
            "--worktree-path",
            self.wt,
            "--branch",
            self.branch,
            "--title",
            "Fix",
            "--body-file",
            self.body,
            *options,
            fail=fail,
        )

    def tick(self, now=MON, *args):
        return self.cli("watch-tick", "--json", "--now", now, *args)

    def read(self):
        return json.loads(self.state.read_text())
