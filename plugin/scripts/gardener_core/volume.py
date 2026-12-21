import os
from pathlib import Path


def ensure(path, create=False):
    """Never create a directory beneath an absent removable mount."""
    path = Path(path).expanduser().resolve()
    for base in map(Path, ("/Volumes", "/mnt", "/media", "/run/media")):
        if base in path.parents:
            parts = path.relative_to(base).parts
            roots = [base / parts[0]]
            if base.name == "media" and len(parts) > 1:
                roots.append(roots[0] / parts[1])
            if not any(os.path.ismount(root) for root in roots):
                raise ValueError("VOLUME_UNAVAILABLE")
    parent = path
    while create and not parent.exists() and parent != parent.parent:
        parent = parent.parent
    if (
        not parent.is_dir()
        or not os.access(parent, os.R_OK | os.W_OK | os.X_OK)
        or os.statvfs(parent).f_flag & os.ST_RDONLY
    ):
        raise ValueError("VOLUME_UNAVAILABLE")
    if create:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path
