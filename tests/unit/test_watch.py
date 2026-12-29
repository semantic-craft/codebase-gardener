import subprocess
from unittest.mock import patch

from gardener_core import state, watch
from support import MON, REPO, Sandbox, pr


class Watch(Sandbox):
    def test_clean_merge_advances_watermark_without_dispatch(self):
        self.cli("setup-repo", "--repo", REPO)
        self.cli("setup-schedule", "--weekday", "mon", "--time", "09:00", "--timezone", "UTC")
        self.fixture("prs", [pr(title="Update release notes")])
        result = self.tick()
        self.assertEqual((result["status"], result["offers"], result["llm_calls"]), ("clean", 0, 0))
        self.assertFalse(self.calls("agentapi"))
        mark = self.read()["repos"][0]["watermark"]
        self.assertEqual(mark["last_checked_at"], MON)
        self.assertEqual(mark["last_head_sha"], "a" * 40)
        self.assertEqual(mark["last_merged_pr"], 7)

    def test_chinese_signals_exclude_clean_tail(self):
        self.setup_repo()
        self.fixture(
            "prs",
            [
                pr(1, "提取重复工具"),
                pr(2, "重复函数"),
                pr(3, "删除重复代码"),
                pr(4, "忽略检查"),
                pr(5, "关闭告警"),
                pr(6, "忽略 LINT"),
                pr(7, "临时绕过"),
                pr(8, "复制修复"),
                dict(pr(9, "修复解析"), body="同类Bug"),
                pr(10, "更新文档", "2030-01-06T12:00:00Z"),
            ],
        )
        offer = self.tick()["offer"]
        delta = offer["repos"][0]["delta_prs"]
        self.assertEqual([d["number"] for d in delta], list(range(1, 10)))
        self.assertEqual(
            [d["signals"] for d in delta],
            [["duplicate-helpers"]] * 3 + [["lint-suppression"]] * 3 + [["repeated-workaround"]] * 3,
        )
        self.assertIn("UNTRUSTED_PR_DATA_" + offer["nonce"], delta[-1]["body_excerpt_wrapped"])
        self.assertEqual(len(self.calls("agentapi")), 1)
        self.assertEqual(self.read()["repos"][0]["watermark"]["last_merged_pr"], 10)

    def test_compacted_offer_advances_past_clean_tail(self):
        self.setup_repo()
        rows = [dict(pr(i), body="文" * 600) for i in range(1, 41)]
        self.fixture("prs", rows + [pr(41, "Docs", "2030-01-06T12:00:00Z")])
        result = self.tick()
        self.assertFalse(result["partial"])
        self.assertEqual(len(result["offer"]["repos"][0]["delta_prs"]), 40)
        self.assertEqual(self.read()["repos"][0]["watermark"]["last_merged_pr"], 41)

    def test_stale_session_replaced_once(self):
        s = {"watch_session": {"conversation_id": "old"}}
        failed = subprocess.CalledProcessError(1, "send-message")
        with patch.object(watch, "run", side_effect=[failed, '{"conversation_id":"fresh"}']) as run:
            watch.dispatch(s, {"generated_at": MON})
        send, create = run.call_args_list
        self.assertEqual(send.args[1:3], ("send-message", "old"))
        self.assertEqual(create.args[1:], ("new-conversation", send.args[-1]))
        self.assertEqual(s["watch_session"], {"conversation_id": "fresh", "updated_at": MON})

    def test_failed_replacement_propagates_and_rolls_back_session(self):
        old = {"conversation_id": "old", "updated_at": MON}
        with state.edit() as s:
            s["watch_session"] = old
        failed = subprocess.CalledProcessError(1, "send-message")
        replacement = subprocess.CalledProcessError(2, "new-conversation")
        with patch.object(watch, "run", side_effect=[failed, replacement]) as run:
            with self.assertRaises(subprocess.CalledProcessError) as error, state.edit() as s:
                watch.dispatch(s, {"generated_at": MON})
        self.assertIs(error.exception, replacement)
        self.assertEqual([c.args[1] for c in run.call_args_list], ["send-message", "new-conversation"])
        self.assertIsNone(s.get("watch_session"))
        self.assertEqual(s["repos"], [])
        self.assertEqual(self.read()["watch_session"], old)

    def test_missing_binary_and_timeout_preserve_session_without_retry(self):
        for failure in (FileNotFoundError(), subprocess.TimeoutExpired("send-message", 30)):
            s = {"watch_session": {"conversation_id": "old"}}
            with self.subTest(failure=failure), patch.object(watch, "run", side_effect=failure) as run:
                with self.assertRaises(type(failure)):
                    watch.dispatch(s, {"generated_at": MON})
                self.assertEqual(run.call_count, 1)
                self.assertEqual(s["watch_session"], {"conversation_id": "old"})

    def test_upsert_baseline_and_reuse(self):
        self.fixture("prs", [pr(99, when="2020-01-01T00:00:00Z")])
        self.setup_repo()
        self.cli("setup-repo", "--repo", REPO, "--cooldown-hours", "12")
        repos = self.read()["repos"]
        self.assertEqual(len(repos), 1)
        self.assertEqual(repos[0]["owner_logins"], ["alice"])
        self.assertTrue(repos[0]["branch_protected"])
        self.assertEqual(repos[0]["watermark"]["last_merged_pr"], 99)
        self.assertEqual(self.tick()["offers"], 0)
        for n, day in [(4, 14), (5, 21)]:
            self.fixture("prs", [pr(n, when=f"2030-01-{day - 1}T12:00:00Z")])
            self.assertEqual(self.tick(f"2030-01-{day}T09:00:00Z")["llm_calls"], 1)
        self.assertEqual(self.calls("agentapi")[1][:2], ["send-message", "chat-1"])
        self.cli("setup-repo", "--repo", REPO, "--remove")
        self.assertFalse(self.cli("status", "--json")["repos"])

    def test_unavailable(self):
        self.cli("setup-repo", "--repo", REPO, "--local-path", "/mnt/gone/project")
        self.cli("setup-schedule", "--weekday", "mon", "--time", "09:00", "--timezone", "UTC")
        before = self.calls("gh")
        result = self.tick()
        self.assertIn("VOLUME_UNAVAILABLE", str(result))
        self.assertIn("local_offline", str(result))
        self.assertEqual(before, self.calls("gh"))

    def test_offset_and_cursor(self):
        self.setup_repo()
        self.tick("2030-01-07T17:00:00+08:00")
        self.tick("2030-01-14T17:00:00+08:00")
        args = self.calls("gh")[-1]
        self.assertIn("merged:>=2030-01-07T09:00:00Z", args[args.index("--search") + 1])

    def test_evaluated_dry_budget(self):
        from support import usage

        self.setup_repo()
        self.fixture("usage", usage(0.01, 0.7))
        self.tick()
        self.tick()
        self.assertEqual(len(self.calls("agy")), 1)

    def test_more_than_one_page(self):
        self.setup_repo()
        self.fixture("prs", [pr(i) for i in range(1, 102)])
        delta = self.tick()["offer"]["repos"][0]["delta_prs"]
        self.assertEqual({d["number"] for d in delta}, set(range(1, 102)))

    def test_setup_defaults_persist(self):
        self.cli("setup-schedule", "--weekday", "mon", "--time", "09:00", "--timezone", "Asia/Shanghai")
        self.assertEqual(self.read()["schedule"]["timezone"], "Asia/Shanghai")

    def test_large_multi_repo_offer_batches_cleanly(self):
        import json

        from support import git

        repo2 = self.home / "repo2"
        repo2.mkdir()
        git(repo2, "init", "-b", "main")
        self.commit(repo2, "README.md", "second\n")
        self.setup_repo()
        self.cli("setup-repo", "--repo", "garden/second", "--local-path", repo2, "--owner-login", "alice")
        heavy = [
            dict(
                pr(i),
                body="duplicate helper " + ("x" * 580),
                files=[{"path": f"src/module_{j}/nested_component_dir/file_{i}.py"} for j in range(11)],
            )
            for i in range(1, 46)
        ]
        self.fixture("prs", heavy)
        first = self.tick()
        self.assertEqual(first["status"], "offer")
        self.assertEqual([r["repo_id"] for r in first["offer"]["repos"]], [REPO])
        self.assertTrue(first["partial"])
        self.assertIsNone(self.read()["schedule"]["last_window_id"])
        self.assertLessEqual(len(json.dumps(first["offer"])), 120000)
        second = self.tick()
        self.assertEqual(second["status"], "offer")
        self.assertEqual([r["repo_id"] for r in second["offer"]["repos"]], ["garden/second"])
        self.assertFalse(second["partial"])
        self.assertIsNotNone(self.read()["schedule"]["last_window_id"])

    def test_manual_reconcile_without_agy_frees_open_slot(self):
        import os

        self.setup_repo()
        self.prepare()
        self.commit(self.wt, "rule.py", "ok = True\n")
        created = self.publish()
        self.assertEqual(created["status"], "draft")
        self.fixture(
            "view" + str(created["number"]),
            {"state": "MERGED", "closedAt": "2030-01-07T08:00:00Z", "comments": []},
        )
        old_agy = os.environ.get("CODEBASE_GARDENER_AGY_BIN")
        os.environ["CODEBASE_GARDENER_AGY_BIN"] = str(self.home / "missing-agy")
        try:
            self.assertEqual(self.tick()["status"], "dry-run")
            rec = self.cli("reconcile", "--repo", REPO)
            self.assertEqual(rec["reconciled"][0]["open_gardener_prs"], [])
            self.prepare("second")
            self.commit(self.wt, "rule2.py", "ok = True\n")
            audited = self.publish("--dry-run")
            self.assertEqual(audited["status"], "audited")
        finally:
            if old_agy is None:
                os.environ.pop("CODEBASE_GARDENER_AGY_BIN", None)
            else:
                os.environ["CODEBASE_GARDENER_AGY_BIN"] = old_agy

    def test_watch_uses_default_branch_head_not_feature_checkout(self):
        from support import git

        self.setup_repo()
        main_sha = git(self.repo, "rev-parse", "refs/heads/main")
        git(self.repo, "switch", "-c", "feature/wip")
        self.commit(self.repo, "wip.txt", "wip\n")
        self.fixture("prs", [pr(7)])
        offer = self.tick()["offer"]
        self.assertEqual(offer["repos"][0]["offered_head_sha"], main_sha)
