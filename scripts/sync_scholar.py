"""Recover a missing daily Scholar update through the existing Pages workflow."""
import argparse
import json
import subprocess
import time

import update_metrics as metrics

REPO = "Klayand/Klayand.github.io"


def dispatch(snapshot):
    # Only public profile fields travel to GitHub. Authentication stays in gh.
    inputs = {"scholar_snapshot": json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))}
    result = subprocess.run(
        ["gh", "workflow", "run", "pages.yml", "--repo", REPO, "--ref", "source", "--json"],
        input=json.dumps(inputs), text=True, capture_output=True, timeout=45,
    )
    if result.returncode:
        raise RuntimeError(f"Unable to start the Pages workflow: {result.stderr.strip()}")
    print("Requested publication", result.stdout.strip(), flush=True)


def sync(config, force=False):
    live = metrics.published_cache(config)["scholar"]
    now = metrics.timestamp()
    if not force and metrics.checked_today(live, now):
        print(f"Already verified today: {live['totals']['citations']} citations at {live['updated_at']}")
        return
    profile_id = config["profile_id"]
    snapshot = metrics.scholar_snapshot(profile_id, now)
    expected = metrics.accept_scholar(live, snapshot, profile_id, now)
    if expected is live:
        print("The published snapshot is already newer.")
        return
    dispatch(snapshot)
    for delay in (25, 15, 20, 30, 45, 45):
        time.sleep(delay)
        current = metrics.published_cache(config)["scholar"]
        if metrics.date_value(current["updated_at"]) < metrics.date_value(now):
            continue
        if current["updated_at"] == now and (current["totals"] != expected["totals"] or
                any(current["papers"].get(uid, {}).get("citations") != p["citations"]
                    for uid, p in snapshot["papers"].items())):
            raise ValueError("The published citations differ from the verified profile")
        print(f"Verified publication: {current['totals']['citations']} citations at {current['updated_at']}")
        return
    raise TimeoutError("Scholar publication is still pending. Check the Pages workflow.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Test recovery even after today's update")
    args = parser.parse_args()
    sync(json.loads((metrics.ROOT / "data/metrics-config.json").read_text()), force=args.force)
