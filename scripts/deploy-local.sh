#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

case "$#:${1:-}" in
    0:|1:--dry-run) ;;
    *) echo "Usage: $0 [--dry-run]" >&2; exit 2 ;;
esac

dest="${HOME:?}/.gemini/config/plugins/codebase-gardener"
if [[ ${SKIP_AGY_VALIDATE:-0} != 1 ]]; then
    agy plugin validate --strict ./plugin
fi
if [[ ${1:-} == --dry-run ]]; then
    echo "Would install ./plugin to $dest"
    exit 0
fi

if [[ -L "$dest" ]]; then
    echo "Refusing to install over a symlink: $dest" >&2
    exit 1
fi
agy plugin install ./plugin
if [[ ! -d "$dest" || -L "$dest" ]]; then
    echo "Expected a real plugin directory at $dest" >&2
    exit 1
fi

python3 - "$dest" <<'PY'
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(sys.argv[1])
if root.stat().st_dev != Path.home().stat().st_dev:
    sys.exit("Plugin must reside on the HOME volume")

# Allow generic mount detection, but no references to a particular disk.
mount = re.compile(rb"/Volumes/[^/\s\"'<>]+")

def inspect(path):
    if path.is_symlink():
        sys.exit(f"Installed symlink: {path.relative_to(root)}")
    if path.is_dir():
        for child in path.iterdir():
            inspect(child)
    elif mount.search(path.read_bytes()):
        sys.exit(f"Volume-specific path in {path.relative_to(root)}")

inspect(root)
if not (root / "plugin.json").is_file():
    sys.exit("Installed manifest missing")
plugins = json.loads(subprocess.check_output(["agy", "plugin", "list", "--json"]))
if not any(p.get("name") == root.name and Path(p["path"]).samefile(root) for p in plugins):
    sys.exit("Installed copy missing from agy plugin list --json")
print(f"Verified local copy and registration: {root.name}")
PY
