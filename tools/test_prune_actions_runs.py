import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("prune_actions", Path(__file__).with_name("prune-actions-runs.py"))
prune = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prune)

class PruneActionsTests(unittest.TestCase):
    def test_purge_all_old_completed_including_successes(self):
        runs = [
            dict(id=i, workflow_id=1, created_at=f"2026-12-0{i}T00:00:00Z",
                 status="completed", conclusion="success")
            for i in range(1, 5)
        ]
        runs[1]["status"]="in_progress"
        runs.extend([
            dict(id=5,workflow_id=2,created_at="2026-12-06T00:00:00Z",status="completed",conclusion="success"),
            dict(id=6,workflow_id=2,created_at="2026-12-07T00:00:00Z",status="in_progress",conclusion=None),
        ])
        self.assertEqual([r["id"] for r in prune.candidates(runs, "2026-12-03T00:00:00Z", 2)], [1,3,5])
    def test_default_retains_recent_and_last_success(self):
        runs=[dict(id=i,workflow_id=1,created_at=str(i),status="completed",conclusion="failure") for i in range(1,7)]
        runs[0]["conclusion"]="success"
        self.assertEqual([r["id"] for r in prune.candidates(runs)], [2,3,4])
