"""Release-only scan. Never print a match, file name or raw Git output."""

import os
import re
import subprocess
import sys
from pathlib import Path

TOKEN = re.compile(
    rb"(?:gh[po]_|github_pat_|(?<!\w)sk-|AIza)[a-zA-Z0-9_-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)


def scan(root):
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    for name in tracked.split(b"\0"):
        path = root / os.fsdecode(name)
        if not path.is_symlink() and path.is_file() and TOKEN.search(path.read_bytes()):
            return False
    args = ["git", "log", "--all", "--root", "-m", "-p", "-U0", "--text", "--no-ext-diff", "--no-textconv"]
    with subprocess.Popen(args, cwd=root, stdout=subprocess.PIPE) as history:
        for line in history.stdout:
            if TOKEN.search(line):
                history.terminate()
                return False
        return history.wait() == 0


if __name__ == "__main__":
    if not scan(Path.cwd()):
        sys.exit("Secret scan failed in tracked files or Git history")
    print("Tracked files and Git history scanned")
