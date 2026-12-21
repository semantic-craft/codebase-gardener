import os

from support import REPO, Sandbox, git

OLD = 1_577_836_800  # 2020-01-01T00:00:00Z, deterministically older than 24h


class Worktree(Sandbox):
    def setUp(self):
        super().setUp()
        self.setup_repo()

    def test_lifecycle(self):
        result = self.cli(
            "worktree", "prepare", "--repo", REPO, "--slug", "sample", "--offered-sha", "a" * 40
        )
        self.assertTrue(result["head_drifted"])
        self.assertFalse(self.tree.exists())
        self.prepare()
        self.assertTrue(self.wt.is_relative_to(self.tree))
        self.assertEqual(git(self.wt, "remote"), "")
        self.assertEqual(git(self.wt, "branch", "--show-current"), self.branch)
        self.assertTrue(self.branch.startswith("gardener/"))
        self.cli("worktree", "cleanup", "--repo", REPO, "--worktree-path", self.repo, fail=True)
        self.cli("worktree", "cleanup", "--repo", REPO, "--worktree-path", self.wt)
        self.assertFalse(self.wt.exists())
        self.assertTrue(self.repo.exists())

    def test_orphan(self):
        self.cli = self.subprocess_cli
        self.prepare()
        os.utime(self.wt, (OLD, OLD))
        self.cli("status")
        self.assertFalse(self.wt.exists())

    def test_no_state_worktrees(self):
        os.environ["CODEBASE_GARDENER_WORKTREE_DIR"] = str(self.store / "trees")
        self.cli("worktree", "prepare", "--repo", REPO, "--slug", "bad", fail=True)
        self.assertFalse((self.store / "trees").exists())

    def test_unpublished_commit_survives(self):
        self.cli = self.subprocess_cli
        self.prepare()
        self.commit(self.wt, "pending", "not published")
        os.utime(self.wt, (OLD, OLD))
        self.cli("status")
        self.assertTrue((self.wt / "pending").exists())
