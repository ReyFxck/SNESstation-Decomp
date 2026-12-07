#!/usr/bin/env python3
"""Remove completed CI runs, without touching source, releases or caches.

Dry-run by default. Requires authenticated gh with Actions write access to
delete. Retains the latest two runs and newest successful run per workflow,
unless --all-before specifies a UTC timestamp; never deletes an active run.
Use --limit to bound API writes.
"""
import argparse
import collections
import json
import subprocess
import time

REPO = "ReyFxck/SNESstation-Decomp"


def candidates(runs, all_before=None, cleanup_workflow_id=None):
    if all_before is not None:
        return sorted((r for r in runs if r["status"] == "completed"
                       and (r["created_at"] <= all_before or r["workflow_id"] == cleanup_workflow_id)),
                      key=lambda r: (r["created_at"], r["id"]))
    groups = collections.defaultdict(list)
    for run in runs:
        groups[run["workflow_id"]].append(run)
    obsolete = []
    for group in groups.values():
        group.sort(key=lambda r: (r["created_at"], r["id"]), reverse=True)
        keep = {r["id"] for r in group[:2]}
        success = next((r for r in group if r["conclusion"] == "success"), None)
        if success:
            keep.add(success["id"])
        obsolete.extend(r for r in group if r["status"] == "completed"
                        and r["id"] not in keep)
    return sorted(obsolete, key=lambda r: (r["created_at"], r["id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--cleanup-workflow-id", type=int, help="Also remove completed runs of this cleanup workflow")
    parser.add_argument("--all-before", help="Purge all completed runs at or before this UTC ISO-8601 timestamp")
    parser.add_argument("--limit", type=int, default=700)
    parser.add_argument("--disable-when-finished", action="store_true",
                        help="Disable the scheduled migration workflow after its final batch")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    endpoint = f"repos/{REPO}/actions/runs?per_page=100"
    raw = subprocess.check_output(
        ["gh", "api", "--paginate", endpoint, "--jq",
         ".workflow_runs[] | {id,workflow_id,created_at,status,conclusion}"],
        text=True,
    )
    runs = [json.loads(line) for line in raw.splitlines() if line.strip()]
    pending = candidates(runs, args.all_before, args.cleanup_workflow_id)
    print(f"Scanned {len(runs)} runs; {len(pending)} obsolete completed runs.")
    if not args.apply:
        print("Dry run: no deletion performed.")
        return
    remaining = int(subprocess.check_output(["gh", "api", "rate_limit", "--jq",
                                            ".resources.core.remaining"], text=True).strip())
    budget = min(args.limit, max(0, remaining - 25))
    print(f"Available deletion budget: {budget}", flush=True)
    removed = 0
    for run in pending[:budget]:
        subprocess.run(["gh", "api", "--method", "DELETE",
                        f"repos/{REPO}/actions/runs/{run['id']}"], check=True)
        removed += 1
        if removed % 50 == 0:
            print(f"Deleted {removed} obsolete runs.", flush=True)
        time.sleep(1)
    print(f"Deleted {removed}; {len(pending)-removed} candidates remain.")
    # A running old job may finish later; never declare the purge complete
    # while such a job still exists. New verification runs stay intact.
    unfinished = any(r["status"] != "completed" and args.all_before is not None
                     and r["created_at"] <= args.all_before for r in runs)
    if args.disable_when_finished and removed == len(pending) and not unfinished:
        subprocess.run(["gh", "api", "--method", "PUT",
                        f"repos/{REPO}/actions/workflows/prune-actions.yml/disable"], check=True)
        print("Migration finished; scheduled cleanup disabled.")


if __name__ == "__main__":
    main()
