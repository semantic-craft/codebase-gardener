import json
import os
import subprocess
import sys

from support import HOOK, MON, ROOT, Sandbox, git


class Hooks(Sandbox):
    def hook(self, payload, **overrides):
        if isinstance(payload, dict):
            payload = json.dumps(payload).encode()
        p = subprocess.run(
            [sys.executable, str(HOOK)],
            input=payload,
            check=False,
            capture_output=True,
            env=dict(os.environ, **overrides),
            timeout=0.5,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, b"")
        if p.stdout:
            value = json.loads(p.stdout)
            self.assertEqual(set(value), {"decision", "reason"})
            self.assertTrue(value["reason"])
            return value["decision"]

    def test_fail_open(self):
        for data in (b"{", b"a" * 2097152, {"tool_name": "bash", "tool_input": 42}):
            self.assertIsNone(self.hook(data))
        self.assertIsNone(
            self.hook(
                {"tool_name": "bash", "cwd": str(self.home), "tool_input": {"cmd": "gh pr merge 3"}}, PATH=""
            )
        )

    def test_narrow(self):
        self.setup_repo()
        s = self.read()
        s["repos"][0]["open_gardener_prs"] = [{"number": 7, "branch": "gardener/a", "created_at": MON}]
        self.state.write_text(json.dumps(s))

        def shell(command):
            return self.hook(
                {"cwd": str(self.repo), "tool_name": "run_command", "tool_input": {"CommandLine": command}}
            )

        self.assertIsNone(shell("gh pr merge 9 --auto"))
        self.assertIsNone(shell("gh pr merge 7 --repo other/project"))
        self.assertEqual(shell("gh pr merge 7"), "deny")
        self.assertEqual(shell("gh -R garden/sample pr merge 7"), "deny")
        nested = self.repo / "other"
        nested.mkdir()
        git(nested, "init", "-b", "main")
        self.assertIsNone(
            self.hook({"cwd": str(nested), "tool_name": "bash", "tool_input": {"cmd": "gh pr merge 7"}})
        )
        git(self.repo, "switch", "-c", "gardener/a")
        for cmd in (
            "gh pr merge 9",
            "git push --force origin main",
            "gh repo delete",
            "git push origin +HEAD:main",
        ):
            self.assertEqual(shell(cmd), "deny", cmd)
        for cmd in ("git push -f origin feature", "echo 'gh pr merge 7'", "deploy --auto", "gh pr view 7"):
            self.assertIsNone(shell(cmd), cmd)
        self.assertEqual(
            self.hook(
                {
                    "cwd": str(self.repo),
                    "tool_profile": {"name": "shell", "input": {"command": "gh pr merge"}},
                    "tool_name": "other",
                }
            ),
            "deny",
        )
        self.state.write_text("{")
        self.assertIsNone(shell("gh pr merge"))

    def test_sidecar(self):
        data = json.loads((ROOT / "plugin/sidecars/weekly-garden-offer/sidecar.json").read_text())
        self.assertEqual(data["agent_permissions"], {"access_grants": []})
        self.assertEqual(
            data["args"], ["${heartbeat_cron}", "python3", "${PLUGIN_ROOT}/scripts/gardener.py", "watch-tick"]
        )
        self.assertEqual(
            data["arguments"][0]["string_arg"]["default_value"], "CRON_TZ=Asia/Shanghai 0 * * * *"
        )
