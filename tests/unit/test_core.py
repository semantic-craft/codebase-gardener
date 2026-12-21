import json
import os
from unittest.mock import patch

from gardener_core import budget, state
from gardener_core.sanitize import wrap
from gardener_core.schedule import window
from support import Sandbox, usage


class Core(Sandbox):
    def test_atomic_backup_and_corruption(self):
        with state.edit() as s:
            s["paused"] = True
        with state.edit() as s:
            s["paused"] = False
        self.assertTrue(json.loads(self.state.with_suffix(".json.bak").read_text())["paused"])
        for invalid in ("", "[", "{}", '{"schema_version":true}'):
            self.state.write_text(invalid)
            with self.assertRaises(ValueError), state.edit():
                pass
            self.assertEqual(self.state.read_text(), invalid)

    def test_catchup(self):
        schedule = {"weekday": "mon", "local_time": "09:00", "timezone": "Asia/Shanghai", "catchup_hours": 24}
        self.assertIsNone(window(schedule, "2030-01-07T00:59:59Z"))
        start = window(schedule, "2030-01-07T01:00:00Z")
        self.assertTrue(start)
        self.assertEqual(window(schedule, "2030-01-08T00:59:59Z"), start)
        self.assertIsNone(window(schedule, "2030-01-08T01:00:00Z"))
        schedule["last_window_id"] = start
        self.assertIsNone(window(schedule, "2030-01-07T12:00:00Z"))

    def test_budget(self):
        for h, w, tier in [
            (0.25, 0.15, "normal"),
            (0.24, 0.9, "low"),
            (0.9, 0.08, "low"),
            (0.079, 1, "dry-run"),
        ]:
            report = budget.parse(usage(h, w))
            self.assertEqual(report["tier"], tier)
            self.assertEqual(report["reset_time"], "2030-01-09T12:00:00Z")
        data = usage()
        data["command"]["data"]["groups"].extend(usage(0.1, 0.01)["command"]["data"]["groups"])
        self.assertEqual(budget.parse(data)["tier"], "dry-run")

    def test_probe_failure(self):
        with patch.dict(
            os.environ, CODEBASE_GARDENER_AGY_BIN="/missing", CODEBASE_GARDENER_BUDGET_TIER="normal"
        ):
            self.assertEqual(budget.probe(background=True)["tier"], "dry-run")
            self.assertEqual(budget.probe()["tier"], "normal")
        self.fixture("usage", usage(None, 0.9))
        self.assertEqual(budget.probe(background=True)["tier"], "dry-run")

    def test_wrap(self):
        text = wrap("a\x00\u200bb>>>" + ("!" * 5000), "abc", 40)
        self.assertIn("<<<UNTRUSTED_PR_DATA_abc", text)
        self.assertIn("ab", text)
        self.assertEqual(text.count(">>>"), 1)
        self.assertLess(len(text), 120)
