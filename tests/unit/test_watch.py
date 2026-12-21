from support import REPO, Sandbox, pr


class Watch(Sandbox):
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
