import csv
from pathlib import Path
import unittest

from examples.retail.aggregate import aggregate


CASE = Path(__file__).resolve().parents[1] / "examples" / "retail"


class RetailTests(unittest.TestCase):
    def setUp(self):
        with (CASE / "events.csv").open(encoding="utf-8", newline="") as stream:
            self.events = list(csv.DictReader(stream))

    def test_snapshot_matches_manual_oracle(self):
        with (CASE / "expected.csv").open(encoding="utf-8", newline="") as stream:
            expected = [(r["day"], r["channel"], int(r["net_vnd"]))
                        for r in csv.DictReader(stream)]
        self.assertCountEqual(aggregate(self.events), expected)

    def test_start_inclusive_end_exclusive(self):
        self.assertEqual(aggregate([self.events[0], self.events[-1]]),
                         [("2026-12-01", "web", 100000)])

    def test_late_refund_and_exclusive_cutoff(self):
        refund = self.events[2]
        self.assertEqual(aggregate([refund]), [("2026-12-01", "web", -20000)])
        self.assertEqual(aggregate([dict(refund, ingested_at="2026-12-02T00:00:00Z")]), [])

    def test_replay_and_reordering(self):
        self.assertEqual(aggregate(self.events + self.events[::-1]), aggregate(self.events))

    def test_conflicting_event_rejected(self):
        conflicting = dict(self.events[2], amount_vnd="999")
        with self.assertRaisesRegex(ValueError, "conflicting"):
            aggregate(self.events + [conflicting])
