import json
import os
import runpy
import subprocess
import sys
from io import BytesIO, TextIOWrapper
from unittest.mock import patch

from support import HOOK, MON, ROOT, Sandbox, git


class Hooks(Sandbox):
    def hook(self, payload, **overrides):
        if isinstance(payload, dict):
            payload = json.dumps(payload).encode()
        config = json.loads((ROOT / "plugin/hooks.json").read_text())
        args = config["hooks"]["PreToolUse"][0]["args"]
        self.assertEqual(args[:-1], ["-S", "-B"])
        p = subprocess.run(
            [sys.executable, *(arg.replace("${PLUGIN_ROOT}", str(ROOT / "plugin")) for arg in args)],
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
            self.assertEqual(value["decision"], "deny")
            return value["decision"]

    def test_large_file_calls_skip_json_unless_disabled(self):
        should_decode = runpy.run_path(str(HOOK))["should_decode"]
        for tool in ("write_file", "read_file"):
            payload = json.dumps(
                {"cwd": "/tmp/codebase-gardener", "tool_name": tool, "tool_input": {"content": "git push"}}
            ).encode()
            payload = payload.replace(b'"git push"', b'"git push ' + b"x" * (262143 - len(payload)) + b'"')
            self.assertIsNone(self.hook(payload))
            self.assertIsNone(self.hook(payload, CODEBASE_GARDENER_NO_FAST_HOOK="1"))
            self.assertIsNone(self.hook(payload + b" "))
            for disabled in ("0", "1", "0"):
                with self.subTest(tool=tool, disabled=disabled), patch.dict(
                    os.environ, CODEBASE_GARDENER_NO_FAST_HOOK=disabled
                ), patch.object(sys, "stdin", TextIOWrapper(BytesIO(payload))), patch(
                    "json.loads", wraps=json.loads
                ) as loads:
                    self.assertEqual(should_decode(payload), disabled == "1")
                    runpy.run_path(str(HOOK), run_name="__main__")
                    self.assertEqual(loads.call_count, int(disabled))

    def test_guarded_commands_with_and_without_fast_hook(self):
        git(self.home, "init", "-b", "gardener/a")
        cwd = str(self.home)
        events = [
            {"tool_name": "shell_command", "tool_input": {"command": "gh pr merge 7"}},
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "gh --repo a/b pr edit 7 --auto"}}},
            {"tool_name": "bash", "tool_input": {"cmd": "gh repo delete"}},
            {"tool_name": "shell", "tool_input": {"script": "git push -f origin main"}},
            {"tool_name": "terminal", "tool_input": {"command": "git push --force origin main"}},
            {"tool_name": "exec_command", "tool_input": {"cmd": "git push --force-with-lease origin main"}},
            {"tool_profile": {"name": "shell", "input": {"command": "git push origin +HEAD:main"}}},
            {"tool_name": "bash", "tool_input": {"cmd": "g''h pr m''erge 7"}},
        ]
        payloads = [json.dumps({"cwd": cwd, **event}).encode() for event in events]
        payloads.append(payloads[0].replace(b"sh", br"\u0073h").replace(b"g", br"\u0067").replace(b"merge", br"\u006derge"))
        payloads.append(payloads[2].decode().encode("utf-16"))
        for payload in payloads:
            with self.subTest(payload=payload):
                self.assertEqual(self.hook(payload), "deny")
                self.assertEqual(self.hook(payload, CODEBASE_GARDENER_NO_FAST_HOOK="1"), "deny")

    def test_merge_at_json_decoding_boundaries(self):
        git(self.home, "init", "-b", "gardener/a")
        # CPython 3.9.6 accepts 993 arrays inside tool_input at module scope.
        nested = b"[" * 993 + b"0" + b"]" * 993
        event = {
            "cwd": str(self.home),
            "tool_name": "shell_command",
            "tool_input": {"command": "gh pr merge 7", "extra": None},
        }
        template = json.dumps(event).encode()
        for extra in (nested, b"9" * 4300, b"9" * 4301):
            payload = template.replace(b"null", extra)
            for disabled in ("0", "1"):
                with self.subTest(size=len(extra), disabled=disabled):
                    decision = self.hook(
                        payload, CODEBASE_GARDENER_NO_FAST_HOOK=disabled, PYTHONINTMAXSTRDIGITS="5000"
                    )
                    self.assertEqual(decision, "deny")
        self.setup_repo()
        state = self.read()
        state["repos"][0]["open_gardener_prs"] = [{"number": 7, "branch": "gardener/a", "created_at": MON}]
        raw_state = json.dumps(state).replace('"created_at"', '"big": ' + "9" * 4301 + ', "created_at"')
        self.state.write_text(raw_state)
        long_pr = {"cwd": str(self.repo), "tool_name": "shell_command", "tool_input": {"command": "gh pr merge " + "0" * 4300 + "7"}}
        for disabled in ("0", "1"):
            self.assertEqual(
                self.hook(long_pr, CODEBASE_GARDENER_NO_FAST_HOOK=disabled, PYTHONINTMAXSTRDIGITS="5000"),
                "deny",
            )

    def test_fail_open(self):
        for data in (b"{", b"a" * 2097152, {"tool_name": "bash", "tool_input": 42}):
            self.assertIsNone(self.hook(data))
        self.assertIsNone(
            self.hook(
                {"tool_name": "bash", "cwd": str(self.home), "tool_input": {"cmd": "gh pr merge 3"}}, PATH=""
            )
        )

    def test_shell_envelopes_match_only_open_gardener_prs_on_main(self):
        self.setup_repo()
        state = self.read()
        state["repos"][0]["open_gardener_prs"] = [{"number": 7, "branch": "gardener/a", "created_at": MON}]
        self.state.write_text(json.dumps(state))
        cwd = str(self.repo)
        cmd = 'gh pr merge 7 --subject "release (hotfix) $(date)"'
        for event in (
            {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd, "Cwd": cwd}}},
            {"toolCall": {"toolName": "run_command", "arguments": {"CommandLine": cmd, "cwd": cwd}}},
            {"cwd": cwd, "toolCall": {"name": "run_command", "input": {"CommandLine": cmd}}},
            {"tool_name": "shell_command", "tool_input": {"command": cmd, "workdir": cwd}},
            {"cwd": cwd, "tool_profile": {"name": "shell", "input": {"command": cmd}}, "tool_input": "raw"},
        ):
            with self.subTest(event=event):
                self.assertEqual(self.hook(event), "deny")

        args = {"CommandLine": 'gh pr merge 7 --subject "release & fixes"', "Cwd": cwd}
        self.assertEqual(self.hook({"toolCall": {"name": "run_command", "args": args}}), "deny")
        git(self.home, "init", "-b", "main")
        fields = {"command": cmd, "workdir": str(self.home)}
        self.assertIsNone(self.hook({"cwd": cwd, "tool_name": "shell_command", "tool_input": fields}))

    def test_command_directory_overrides_session_repo(self):
        git(self.home, "init", "-b", "gardener/a")
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        cmd = "git push --force origin main"
        for session, workdir, expected in ((self.home, self.repo, None), (self.repo, self.home, "deny")):
            args = {"CommandLine": cmd, "Cwd": str(workdir)}
            fields = {"command": cmd, "workdir": str(workdir)}
            for event in (
                {"toolCall": {"name": "run_command", "args": args}},
                {"tool_name": "shell_command", "tool_input": fields},
            ):
                with self.subTest(event=event):
                    self.assertEqual(self.hook({"cwd": str(session), **event}), expected)

    def test_invalid_tool_calls_fail_open(self):
        git(self.home, "init", "-b", "gardener/a")
        cmd = "git push --force origin main"
        for event in (
            {"toolCall": 42},
            {"toolCall": {"name": "run_command", "args": {"CommandLine": [cmd]}}},
            {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd, "Cwd": None}}},
            {"tool_name": "shell_command", "tool_input": {"command": cmd, "workdir": ""}},
            {"tool_name": "shell_command", "tool_input": {"command": cmd, "cwd": []}},
            {"tool_name": "shell_command", "tool_input": {"command": cmd, "workdir": "missing"}},
            {"tool_name": "shell_command", "tool_input": {"command": cmd + "'"}},
        ):
            with self.subTest(event=event):
                self.assertIsNone(self.hook({"cwd": str(self.home), **event}))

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
