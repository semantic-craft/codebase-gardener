from multiprocessing import get_context
from unittest.mock import patch

from gardener_core import state, volume
from support import Sandbox


def append_repo(n):
    with state.edit() as s:
        s["repos"].append(
            {
                "repo_id": "owner/r" + str(n),
                "default_branch": "main",
                "enabled": True,
                "max_open_prs": 1,
                "cooldown_hours": 24,
                "watermark": {},
                "open_gardener_prs": [],
            }
        )


class Storage(Sandbox):
    def test_ten_writers(self):
        processes = [get_context("fork").Process(target=append_repo, args=(i,)) for i in range(10)]
        for p in processes:
            p.start()
        for p in processes:
            p.join(5)
            self.assertEqual(p.exitcode, 0)
        self.assertEqual(len(self.read()["repos"]), 10)

    def test_interrupted(self):
        append_repo(0)
        old = self.state.read_bytes()
        with patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
            append_repo(1)
        self.assertEqual(self.state.read_bytes(), old)

    def test_offline(self):
        for root in ("/Volumes/gone", "/media/gone", "/mnt/gone", "/run/media/user/gone"):
            with patch("os.path.ismount", return_value=False), patch("pathlib.Path.mkdir") as mkdir:
                with self.assertRaisesRegex(ValueError, "VOLUME_UNAVAILABLE"):
                    volume.ensure(root + "/project", create=True)
                mkdir.assert_not_called()
