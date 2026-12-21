import json
import os
import subprocess

from .commands import run

TIERS = ("normal", "low", "dry-run")


def parse(data):
    buckets = {}
    for group in data["command"]["data"]["groups"]:
        for b in group["buckets"]:
            name = b["window"]
            if name not in ("5h", "weekly"):
                continue
            left = b["remaining_fraction"]
            if type(left) not in (int, float) or not 0 <= left <= 1 or not isinstance(b["reset_time"], str):
                raise ValueError("invalid bucket")
            if name not in buckets or left < buckets[name]["remaining_fraction"]:
                buckets[name] = b
    h, w = (buckets[k]["remaining_fraction"] for k in ("5h", "weekly"))
    tier = "normal" if h >= 0.25 and w >= 0.15 else "low" if min(h, w) >= 0.08 else "dry-run"
    limiting = "5h" if h <= w else "weekly"
    return {
        "tier": tier,
        "probe_status": "ok",
        "reset_time": buckets[limiting]["reset_time"],
        "buckets": buckets_summary(buckets),
    }


def buckets_summary(buckets):
    return {
        k: {"remaining_fraction": b["remaining_fraction"], "reset_time": b["reset_time"]}
        for k, b in buckets.items()
    }


def probe(override=None, background=False):
    tier = override or (not background and os.getenv("CODEBASE_GARDENER_BUDGET_TIER"))
    if tier in TIERS:
        return {"tier": tier, "probe_status": "override"}
    try:
        return parse(
            json.loads(run(os.getenv("CODEBASE_GARDENER_AGY_BIN", "agy"), "usage", "--json", timeout=5))
        )
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return {"tier": "dry-run" if background else "low", "probe_status": "unavailable"}
