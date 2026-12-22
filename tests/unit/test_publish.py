import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from support import REPO, Sandbox, git


class PublishCredentials(Sandbox):
    def setUp(self):
        super().setUp()
        self.setup_repo()
        self.prepare()
        self.commit(self.wt, "helpers.py", "def ratio(n, d):\n    return n / d if d else 0\n")

    def capture_publish(self, *extra, fake_https_base=None):
        from gardener import entry
        from stub import endpoint

        recorded = []
        original = subprocess.run

        def transport(cmd, **kwargs):
            name = os.path.basename(cmd[0])
            recorded.append((list(cmd), dict(kwargs.get("env") or {})))
            git_cmd = cmd[4:] if name == "with-secrets" and len(cmd) > 4 else cmd
            if fake_https_base and os.path.basename(git_cmd[0]) == "git":
                if "ls-remote" in git_cmd:
                    out = f"{fake_https_base}\trefs/heads/main\n".encode()
                    return subprocess.CompletedProcess(cmd, 0, stdout=out)
                if "push" in git_cmd:
                    return subprocess.CompletedProcess(cmd, 0, stdout=b"")
            if name != "gh":
                return original(cmd, **kwargs)
            stdin_data = kwargs.get("input")
            stdin_text = stdin_data.decode() if isinstance(stdin_data, bytes) else (stdin_data or "")
            output = StringIO()
            with patch.object(sys, "stdin", StringIO(stdin_text)), redirect_stdout(output):
                endpoint(name, list(cmd[1:]))
            return subprocess.CompletedProcess(cmd, 0, stdout=output.getvalue().encode())

        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr), patch("subprocess.run", transport):
            code = entry(
                [
                    "publish",
                    "--repo",
                    REPO,
                    "--worktree-path",
                    str(self.wt),
                    "--branch",
                    self.branch,
                    "--title",
                    "Fix",
                    "--body-file",
                    str(self.body),
                    *extra,
                ]
            )
        self.assertEqual(code, 0, stderr.getvalue())
        return json.loads(stdout.getvalue()), recorded

    def path_without_with_secrets(self):
        stub = self.home / "with-secrets"
        if stub.exists() or stub.is_symlink():
            stub.unlink()
        return os.pathsep.join(
            entry
            for entry in os.environ["PATH"].split(os.pathsep)
            if not shutil.which("with-secrets", path=entry)
        )

    def test_env_gh_token_skips_with_secrets_and_forwards_token(self):
        with patch.dict(os.environ, {"GH_TOKEN": "test-env-token"}):
            result, recorded = self.capture_publish()
        self.assertEqual((result["status"], result["number"], result["auto_merge"]), ("draft", 42, False))
        self.assertFalse(self.calls("with-secrets"))
        gh_calls = [(cmd, env) for cmd, env in recorded if os.path.basename(cmd[0]) == "gh"]
        self.assertEqual(len(gh_calls), 1)
        self.assertIn("--draft", gh_calls[0][0])
        self.assertEqual(gh_calls[0][1].get("GH_TOKEN"), "test-env-token")
        # Local bare remotes and pre-audit git commands never receive GH_TOKEN.
        git_calls = [(cmd, env) for cmd, env in recorded if os.path.basename(cmd[0]) == "git"]
        self.assertGreaterEqual(len(git_calls), 2)
        for cmd, env in git_calls:
            self.assertNotIn("GH_TOKEN", env, cmd)

    def test_https_transport_uses_env_gh_token_without_with_secrets(self):
        base = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "remote", "set-url", "origin", f"https://github.com/{REPO}.git")
        with patch.dict(os.environ, {"GH_TOKEN": "test-env-token"}):
            result, recorded = self.capture_publish(fake_https_base=base)
        self.assertEqual(result["status"], "draft")
        self.assertFalse(self.calls("with-secrets"))
        https_calls = [
            (cmd, env)
            for cmd, env in recorded
            if os.path.basename(cmd[0]) == "gh"
            or (os.path.basename(cmd[0]) == "git" and ("ls-remote" in cmd or "push" in cmd))
        ]
        self.assertEqual(len(https_calls), 3)
        for cmd, env in https_calls:
            self.assertEqual(env.get("GH_TOKEN"), "test-env-token", cmd)
        # Pre-audit git commands stay isolated from GH_TOKEN.
        local_git_calls = [
            (cmd, env)
            for cmd, env in recorded
            if os.path.basename(cmd[0]) == "git" and "ls-remote" not in cmd and "push" not in cmd
        ]
        self.assertTrue(local_git_calls)
        for cmd, env in local_git_calls:
            self.assertNotIn("GH_TOKEN", env, cmd)

    def test_absent_token_with_with_secrets_uses_wrapper(self):
        for idx, env_patch in enumerate(({}, {"GH_TOKEN": ""})):
            with self.subTest(env_patch=env_patch):
                if idx > 0:
                    state = self.read()
                    state["repos"][0]["open_gardener_prs"] = []
                    self.state.write_text(json.dumps(state))
                    self.prepare(slug=f"duplicate-helpers-{idx}")
                    self.commit(self.wt, "helpers.py", "def ratio(n, d):\n    return n / d if d else 0\n")
                if self.log.exists():
                    self.log.unlink()
                if env_patch:
                    with patch.dict(os.environ, env_patch):
                        result, recorded = self.capture_publish()
                else:
                    result, recorded = self.capture_publish()
                self.assertEqual(result["status"], "draft")
                self.assertEqual(
                    [c[:4] for c in self.calls("with-secrets")], [["--keys", "GH_TOKEN", "--", "gh"]]
                )
                wrapper_calls = [
                    env for cmd, env in recorded if os.path.basename(cmd[0]) == "with-secrets"
                ]
                self.assertEqual(len(wrapper_calls), 1)
                self.assertNotIn("GH_TOKEN", wrapper_calls[0])

    def test_absent_token_with_with_secrets_wraps_https_transport(self):
        base = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "remote", "set-url", "origin", f"https://github.com/{REPO}.git")
        result, recorded = self.capture_publish(fake_https_base=base)
        self.assertEqual(result["status"], "draft")
        wrapper_calls = [
            (cmd, env) for cmd, env in recorded if os.path.basename(cmd[0]) == "with-secrets"
        ]
        self.assertEqual(len(wrapper_calls), 3)
        self.assertEqual(
            [cmd[:4] for cmd, _ in wrapper_calls],
            [["with-secrets", "--keys", "GH_TOKEN", "--"]] * 3,
        )
        self.assertEqual([os.path.basename(cmd[4]) for cmd, _ in wrapper_calls], ["git", "git", "gh"])
        for cmd, env in wrapper_calls:
            self.assertNotIn("GH_TOKEN", env, cmd)

    def test_absent_token_without_with_secrets_falls_back_to_gh(self):
        clean_path = self.path_without_with_secrets()
        with patch.dict(os.environ, {"PATH": clean_path}):
            self.assertIsNone(shutil.which("with-secrets"))
            result, recorded = self.capture_publish()
        self.assertEqual((result["status"], result["number"], result["auto_merge"]), ("draft", 42, False))
        self.assertFalse(self.calls("with-secrets"))
        gh_calls = [(cmd, env) for cmd, env in recorded if os.path.basename(cmd[0]) == "gh"]
        self.assertEqual(len(gh_calls), 1)
        self.assertIn("--draft", gh_calls[0][0])
        self.assertNotIn("GH_TOKEN", gh_calls[0][1])

    def test_absent_token_without_with_secrets_https_falls_back_to_native_auth(self):
        base = git(self.repo, "rev-parse", "HEAD")
        git(self.repo, "remote", "set-url", "origin", f"https://github.com/{REPO}.git")
        clean_path = self.path_without_with_secrets()
        with patch.dict(os.environ, {"PATH": clean_path}):
            self.assertIsNone(shutil.which("with-secrets"))
            result, recorded = self.capture_publish(fake_https_base=base)
        self.assertEqual((result["status"], result["number"], result["auto_merge"]), ("draft", 42, False))
        self.assertFalse(self.calls("with-secrets"))
        self.assertFalse([cmd for cmd, _ in recorded if os.path.basename(cmd[0]) == "with-secrets"])
        remote_calls = [
            (cmd, env)
            for cmd, env in recorded
            if os.path.basename(cmd[0]) == "gh"
            or (os.path.basename(cmd[0]) == "git" and ("ls-remote" in cmd or "push" in cmd))
        ]
        self.assertEqual(len(remote_calls), 3)
        for cmd, env in remote_calls:
            self.assertNotIn("GH_TOKEN", env, cmd)

    def test_dry_run_never_leaks_env_gh_token(self):
        with patch.dict(os.environ, {"GH_TOKEN": "test-env-token"}):
            result, recorded = self.capture_publish("--dry-run")
        self.assertEqual(result["status"], "audited")
        self.assertFalse(self.calls("with-secrets"))
        self.assertFalse([cmd for cmd, _ in recorded if os.path.basename(cmd[0]) in ("with-secrets", "gh")])
        for cmd, env in recorded:
            self.assertNotIn("GH_TOKEN", env, cmd)
