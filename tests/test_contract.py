import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import contract, reconcile


class ReviewTests(unittest.TestCase):
    def test_recovery_checks_each_boundary_and_physical_replay(self):
        before = {"data": "previous", "state": "w1"}
        expected = {"data": "complete", "state": "w2"}
        evidence = dict(before=before, expected=expected, failed=before.copy(),
                        retried=expected.copy(), replayed=expected.copy(),
                        fault_seen=True, replay_writes=0)
        self.assertEqual(contract.recovery(evidence)["status"], "PASS")
        for phase in ("failed", "retried", "replayed"):
            for field in ("data", "state"):
                bad = {**evidence, phase: {**evidence[phase], field: "partial"}}
                self.assertIn(phase, contract.recovery(bad)["failed"])
                self.assertEqual(contract.recovery(bad)["status"], "FAIL")
        self.assertEqual(contract.recovery(dict(evidence, replay_writes=1))["status"], "FAIL")
        for bad in ({}, dict(evidence, fault_seen=False), dict(evidence, replay_writes=False),
                    dict(evidence, before={}), dict(evidence, retried={"data": "", "state": "w2"})):
            self.assertEqual(contract.recovery(bad)["status"], "NOT_RUN")

    def test_join_detects_key_swap_even_when_total_is_stable(self):
        expected = [("s", 1), ("s", 2)]
        contract.check_grain(expected, reversed(expected))
        contract.check_grain([1, 1, 2], [1, 2, 1])
        with self.assertRaisesRegex(ValueError, "1.*1"):
            contract.check_grain(expected, [("s", 1)] * 2)
        with self.assertRaises(ValueError):
            contract.check_grain([], [])

    def test_history_preserves_gaps_and_cutoff(self):
        history = [("x", 5, None, 4), ("x", 1, 3, 1), ("y", 1, 2, 1)]
        self.assertEqual(contract.active_keys(history, known=4, at=2), {"x"})
        self.assertEqual(contract.active_keys(history, known=4, at=3), set())
        self.assertEqual(contract.active_keys(history, known=4, at=5), {"x"})
        for extra in (("x", 3, 4, 5), ("x", 3, 3, 1), ("x", 2, 4, 1), ("x", 6, 7, 2)):
            with self.assertRaises(ValueError):
                contract.active_keys(history + [extra], known=4, at=1)


class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.left, self.right = [Path(tmp.name) / n for n in ("a.csv", "b.csv")]
        self.spec = {
            "dataset": "prices",
            "key": ["id", "ts"],
            "columns": {
                "id": "text",
                "ts": "utc",
                "price": "decimal(38,18)",
                "unit": "text",
                "n": "integer",
                "note": "text",
            },
            "nullable": ["note"],
            "constants": {"unit": "USD"},
        }
        self.head = "id,ts,price,unit,n,note\n"
        self.row = "01,2026-01-01T00:00:00Z,1.010,USD,2,\n"
        self.left.write_text(self.head + self.row)

    def run_case(self, text, state=None):
        self.right.write_text(text)
        return contract.compare(self.spec, self.left, self.right, state)

    def test_decimal_and_utc_normalization(self):
        self.assertEqual(contract.utc("2026-12-10T00:00:00.1Z").microsecond, 100000)
        text = self.head + self.row.replace("1.010", "1.01").replace("Z", "+00:00")
        self.assertEqual(self.run_case(text)["status"], "PASS")
        for a, b in [("1.010", "1.010000000000000001"), (",2,", ",3,"), ("01,", "1,")]:
            with self.subTest(change=b):
                self.assertEqual(self.run_case(self.head + self.row.replace(a, b))["status"], "FAIL")

    def test_invalid_inputs_rejected(self):
        for bad in [
            self.head,
            self.head + self.row * 2,
            self.head.replace("note", "extra") + self.row,
            self.head.replace("note", "unit") + self.row,
            self.head + self.row.rstrip(",\n"),
        ]:
            with self.assertRaises(ValueError):
                self.run_case(bad)
        for a, b in [
            ("USD", "VND"),
            ("01,", ","),
            ("Z", "+07:00"),
            ("Z", ""),
            ("1.010", "NaN"),
            ("1.010", "1e-1"),
            ("1.010", "0." + "2" * 19),
            ("1.010", "2" * 21),
            (",2,", ",2.0,"),
        ]:
            with self.subTest(change=b), self.assertRaises(ValueError):
                self.run_case(self.head + self.row.replace(a, b))

    def test_replay_requires_evidence_per_key(self):
        self.spec["replay"] = True
        text = self.head + self.row
        self.assertEqual(self.run_case(text)["status"], "NOT_RUN")
        marks = {"a": "2026-01-02T00:00:00Z", "b": "2026-01-03T00:00:00Z"}
        state = dict(
            before=marks,
            after=marks,
            expected=marks,
            actual_writes=0,
            reported_writes=0,
            unchanged_writes=0,
        )
        self.assertEqual(self.run_case(text, state)["status"], "PASS")
        for change in [
            dict(after={"b": marks["b"]}),
            dict(unchanged_writes=1, actual_writes=1, reported_writes=1),
            dict(after={**marks, "a": "2026-01-01T00:00:00Z"}),
            dict(reported_writes=1),
            dict(after={**marks, "a": marks["b"]}),
        ]:
            self.assertEqual(self.run_case(text, {**state, **change})["status"], "FAIL")
        for change in [dict(before={}), dict(unchanged_writes=False), dict(actual_writes=-1)]:
            with self.assertRaises(ValueError):
                self.run_case(text, {**state, **change})

    def test_malformed_spec_and_same_input(self):
        with self.assertRaises(ValueError):
            contract.compare(self.spec, self.left, self.left)
        for change in [
            dict(extra=True),
            dict(key=[]),
            dict(nullable=["id"]),
            dict(replay="false"),
            dict(key=["unknown"]),
            dict(columns={"ts": "time", "id": "text"}),
        ]:
            with self.assertRaises(ValueError):
                contract.compare({**self.spec, **change}, self.left, self.right)

    def test_two_way_counts_and_duplicate_json(self):
        self.left.write_text(self.head + self.row + self.row.replace("01,", "02,"))
        self.right.write_text(
            self.head + self.row.replace("01,", "03,") + self.row.replace("1.010", "1.011")
        )
        result = contract.compare(self.spec, self.left, self.right)
        self.assertEqual([result[k] for k in ("missing", "extra", "changed")], [1, 1, 1])
        self.left.write_text('{"key": [], "key": ["id"]}')
        with self.assertRaises(ValueError):
            contract.load(self.left)

    def test_example_contracts_detect_all_sixteen_faults(self):
        folder = Path(__file__).resolve().parents[1] / "examples/contracts"
        ts = "2026-12-10T00:00:00Z"
        cases = [
            (
                "candles",
                "number_of_trades",
                dict(
                    symbol="X",
                    venue="binance",
                    interval="1h",
                    bar_ts=ts,
                    number_of_trades=7,
                    close="1.01",
                    volume="1.5",
                ),
                dict(
                    close="1.010000000000000001",
                    volume="2",
                    venue="other",
                    bar_ts="2026-12-10T01:00:00Z",
                ),
                5,
            ),
            (
                "events",
                "received_epoch",
                dict(
                    id=1,
                    received_epoch=1796860800,
                    event_name="view",
                    session_id="",
                    received_at=ts,
                    event_data="{}",
                ),
                dict(
                    event_name="click",
                    session_id="s",
                    received_at="2026-12-10T00:00:01Z",
                    event_data='{"v":1}',
                ),
                3,
            ),
        ]

        def write(path, rows):
            with path.open("w", newline="", encoding="utf-8") as output:
                writer = csv.DictWriter(output, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)

        for name, value, first, changes, baseline_count in cases:
            spec = contract.load(folder / (name + ".json"))
            second = {**first, **({"symbol": "Y"} if name == "candles" else {"id": 2})}
            write(self.left, [first, second])
            write(self.right, [second, first])
            self.assertEqual(contract.compare(spec, self.left, self.right)["status"], "PASS")
            base = reconcile.read_rows(self.left, spec["key"], value)
            faults = {
                "missing": [first],
                "duplicate": [first, second, first],
                "schema": [dict(r, extra=1) for r in (first, second)],
            }
            for col, new in {**changes, value: 0}.items():
                faults[col] = [{**first, col: new}, second]
            caught = 0
            for fault, rows in faults.items():
                with self.subTest(dataset=name, fault=fault):
                    write(self.right, rows)
                    try:
                        caught += reconcile.read_rows(self.right, spec["key"], value) != base
                    except ValueError:
                        caught += 1
                    if fault in ("schema", "duplicate", "venue"):
                        with self.assertRaises(ValueError):
                            contract.compare(spec, self.left, self.right)
                    else:
                        self.assertEqual(contract.compare(spec, self.left, self.right)["status"], "FAIL")
            self.assertEqual(caught, baseline_count)
