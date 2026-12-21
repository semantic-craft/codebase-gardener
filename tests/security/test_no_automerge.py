import json

from support import MON, Sandbox, git


class Publishing(Sandbox):
    def setUp(self):
        super().setUp()
        self.setup_repo()
        self.prepare()

    def test_forbidden(self):
        self.commit(self.wt, "ok", "changed")
        for pair in [("--branch", "main"), ("--branch", "regular"), ("--force",), ("--auto",), ("merge",)]:
            self.publish(*pair, fail=True)
        s = self.read()
        s["repos"][0]["open_gardener_prs"] = [{"number": 1, "branch": "gardener/test", "created_at": MON}]
        self.state.write_text(json.dumps(s))
        self.assertIn("limit", self.publish(fail=True))
        self.assertFalse(self.calls("with-secrets"))
        self.assertEqual(git(self.remote, "branch", "--list", "gardener/*"), "")

    def test_hidden_commits(self):
        self.commit(self.wt, ".env", "bad")
        git(self.wt, "rm", ".env")
        git(self.wt, "commit", "-m", "undo")
        self.commit(self.wt, "ok", "hi")
        self.publish(fail=True)
        self.assertFalse(self.calls("with-secrets"))

    def test_radius(self):
        self.commit(self.wt, "large", "x\n" * 201)
        self.assertIn("limit", self.publish(fail=True))
        self.assertFalse(self.calls("with-secrets"))

    def test_package_scripts(self):
        self.commit(self.wt, "package.json", '{"scripts":{"check":"test"}}')
        self.assertIn("blocked", self.publish(fail=True))
        self.assertFalse(self.calls("with-secrets"))

    def test_remote_drift(self):
        git(self.remote, "update-ref", "-d", "refs/heads/main")
        self.commit(self.wt, "ok", "edited")
        self.assertIn("drift", self.publish(fail=True))
        self.assertEqual(git(self.remote, "branch", "--list", "gardener/*"), "")
        self.assertFalse(self.calls("with-secrets"))
