from gardener_core.sanitize import clean
from support import Sandbox


class Secrets(Sandbox):
    def test_blocked_paths(self):
        from gardener_core.publish import blocked

        for path in (
            ".env.dev",
            "x/.env",
            "a.key",
            "a.pem",
            "~/.private_keys/dummy",
            "~/Archive/item",
            ".secrets",
            ".git/config",
            ".gitmodules",
            ".circleci/config.yml",
            "hooks/a.py",
            "Jenkinsfile",
            ".gitlab-ci.yml",
        ):
            self.assertTrue(blocked(path), path)
        self.assertFalse(blocked("src/demo.py"))

    def test_body_and_diff(self):
        self.setup_repo()
        self.prepare()
        token = "ghp_" + "x" * 36
        self.commit(self.wt, "code.py", token)
        report = self.publish(fail=True)
        self.assertIn("secret", report)
        self.assertNotIn(token, report)
        for prefix in ("ghp_", "gho_", "github_pat_", "sk-", "AIza", "BEGIN RSA PRIVATE KEY"):
            secret = prefix + "x" * 24
            self.assertNotIn(secret, clean(secret))
            self.body.write_text(secret)
            report = self.publish(fail=True)
            self.assertNotIn(secret, report)
            self.assertIn("secret", report)
        self.assertFalse(self.calls("with-secrets"))

    def test_private_body_file(self):
        self.setup_repo()
        self.prepare()
        self.commit(self.wt, "ok", "x")
        self.body = self.home / "Archive" / "note"
        self.body.parent.mkdir()
        self.body.write_text("private")
        self.assertIn("blocked", self.publish(fail=True))

    def test_ordinary_hyphenated_names(self):
        self.assertEqual(clean("task-runner risk-free"), "task-runner risk-free")

    def test_argparse_redaction(self):
        token = "ghp_" + "f" * 32
        self.assertNotIn(token, self.cli("status", "--" + token, fail=True))
