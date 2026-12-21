import json
import subprocess
import sys

from support import CLI, MON, Sandbox, pr


class BudgetGuard(Sandbox):
    def setUp(self):
        super().setUp()
        self.setup_repo()
        self.fixture("prs", [pr()])

    def test_pause_and_catchup(self):
        self.cli("pause", "--on")
        self.assertEqual(self.tick()["status"], "paused")
        self.cli("pause", "--off")
        self.assertEqual(self.tick("2030-01-08T09:00:00Z")["llm_calls"], 0)
        self.assertFalse(self.calls("agy"))
        self.assertEqual(self.tick("2030-01-08T08:59:59Z")["llm_calls"], 1)
        self.assertEqual(self.tick()["llm_calls"], 0)
        self.assertEqual(len(self.calls("agy")), 1)

    def test_cooldown(self):
        s = self.read()
        s["repos"][0]["watermark"]["last_pass_at"] = "2030-01-07T00:00:00Z"
        self.state.write_text(json.dumps(s))
        self.assertEqual(self.tick()["llm_calls"], 0)
        self.assertFalse(self.calls("agentapi"))

    def test_dry_run(self):
        before = self.read()
        self.assertEqual(self.tick(MON, "--dry-run")["llm_calls"], 0)
        self.assertEqual(self.read(), before)
        self.assertFalse(self.calls("agentapi"))

    def test_five_ticks(self):
        processes = [
            subprocess.Popen(
                [sys.executable, str(CLI), "watch-tick", "--json", "--now", MON], stdout=subprocess.PIPE
            )
            for _ in range(5)
        ]
        results = [json.loads(p.communicate(timeout=15)[0]) for p in processes]
        self.assertEqual(sum(r["llm_calls"] for r in results), 1)
        self.assertEqual(len(self.calls("agentapi")), 1)
        self.assertEqual(len(self.calls("agy")), 1)
