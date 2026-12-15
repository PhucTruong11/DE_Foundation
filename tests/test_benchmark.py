import unittest
from pathlib import Path
from tools import benchmark, contract


class BenchmarkTests(unittest.TestCase):
    def test_human_review_summary(self):
        header = "scope,confirmed,minutes,rounds,first_pass,escaped"
        rows = [header, "week1,yes,10,0,yes,0", "week1,yes,15,2,no,3"]
        result = benchmark.review_summary(rows)
        self.assertEqual(result, dict(status="PASS", samples=2, median_minutes=12.5,
                                     mean_rounds=1, first_pass_rate=0.5, escape_rate=0.5))
        for data in ([], [header], [header, ",yes,2,0,yes,0"], rows + ["week1,no,2,0,yes,0"],
                     rows + ["week1,yes,2,0,yes,NOT_RUN"]):
            self.assertEqual(benchmark.review_summary(data)["status"], "NOT_RUN")
        for bad in ("week1,yes,nan,0,yes,0", "week1,yes,2,-1,no,0", "week1,yes,2,3,yes,0",
                    "week1,yes,2,0,yes,-1", "week1,yes,0,1,no,0,extra", "other,yes,2,0,yes,0"):
            with self.assertRaises(ValueError):
                benchmark.review_summary(rows + [bad])

    def test_usage_counts_one_completed_session_once(self):
        def event(kind, **fields):
            return dict(type="event_msg", payload=dict(type=kind, **fields))

        usage = dict(input_tokens=100, cached_input_tokens=80, output_tokens=20,
                     reasoning_output_tokens=10, total_tokens=120)
        counter = event("token_count", info=dict(total_token_usage=dict(usage, private="secret")))
        start, end = event("task_started"), event("task_complete")
        self.assertEqual(benchmark.session_usage([start, counter, counter, end]), usage)
        for events in ([start, end], [start, counter], [start, counter, end, start, end]):
            with self.assertRaises(ValueError):
                benchmark.session_usage(events)
        for change in (dict(total_tokens=121), dict(cached_input_tokens=101), dict(output_tokens=True)):
            bad = event("token_count", info=dict(total_token_usage=dict(usage, **change)))
            with self.assertRaises(ValueError):
                benchmark.session_usage([start, bad, end])

    def test_session_metrics_reports_uncached_calls_and_elapsed(self):
        usage = dict(input_tokens=500, cached_input_tokens=420, output_tokens=80,
                     reasoning_output_tokens=20, total_tokens=580)
        events = [
            dict(timestamp="2026-12-15T01:00:00.000Z", type="event_msg", payload=dict(type="task_started")),
            dict(type="response_item", payload=dict(type="function_call", name="shell")),
            dict(type="response_item", payload=dict(type="custom_tool_call", name="apply_patch")),
            dict(type="event_msg", payload=dict(type="token_count", info=dict(total_token_usage=usage))),
            dict(timestamp="2026-12-15T01:00:12.500Z", type="event_msg", payload=dict(type="task_complete")),
        ]
        metrics = benchmark.session_metrics(events)
        self.assertEqual(metrics["uncached_input_tokens"], 80)
        self.assertEqual(metrics["tool_calls"], 2)
        self.assertEqual(metrics["elapsed_seconds"], 12.5)
        self.assertEqual(metrics["total_tokens"], 580)

    def setUp(self):
        self.row = dict(
            case="replay",
            snapshot="S",
            cache="warm",
            environment="local",
            data="PASS",
            state="PASS",
            elapsed_ms=2,
            writes=0,
        )

    def test_pair_guards(self):
        a = dict(self.row, elapsed_ms=4)
        result = benchmark.summarize([a] * 3, [self.row] * 3)
        self.assertEqual(result["elapsed_ms"]["reduction_pct"], 50)
        self.assertIsNone(result["writes"]["reduction_pct"])
        self.assertIsNone(result["elapsed_ms"]["p95_after"])
        self.assertEqual(benchmark.summarize([a] * 20, [self.row] * 20)["elapsed_ms"]["p95_after"], 2)
        for change in [
            dict(cache="cold"),
            dict(case="initial"),
            dict(snapshot="Y"),
            dict(environment="x"),
            dict(elapsed_ms=-1),
            dict(elapsed_ms=float("nan")),
            dict(writes=True),
            dict(state="bad"),
        ]:
            with self.assertRaises(ValueError):
                benchmark.summarize([a], [{**self.row, **change}])
        with self.assertRaises(ValueError):
            benchmark.summarize([a, a], [self.row])
        self.assertEqual(benchmark.summarize([a], [dict(self.row, data="FAIL")])["status"], "FAIL")
        self.assertEqual(
            benchmark.summarize([a], [dict(self.row, state="NOT_RUN")])["status"], "NOT_RUN"
        )

    def test_csv_trial_and_wrong_input(self):
        folder = Path(__file__).resolve().parents[1] / "examples/retail"
        spec = contract.load(folder / "contract.json")
        expected = folder / "expected.csv"
        result = benchmark.csv_trial(spec, expected, folder / "correct.csv", "net_vnd", 3)
        self.assertEqual(result["summary"]["after_passed"], 3)
        self.assertEqual(len(result["samples"]["before"]), 3)
        with self.assertRaises(ValueError):
            benchmark.csv_trial(spec, expected, folder / "wrong.csv", "net_vnd", 3)
        with self.assertRaises(ValueError):
            benchmark.csv_trial(spec, expected, folder / "correct.csv", "channel", 3)

    def test_alternate_and_record_failure(self):
        calls = []

        def before():
            calls.append("A")
            return "PASS"

        def after():
            calls.append("B")
            return "FAIL" if len(calls) == 4 else "PASS"

        context = {k: self.row[k] for k in benchmark.CONTEXT}
        result = benchmark.measure(before, after, 2, context)
        self.assertEqual("".join(calls), "ABABBAAB")
        self.assertEqual(result["summary"]["status"], "FAIL")
        self.assertEqual(result["summary"]["after_passed"], 1)

    def test_collect_runner_metrics(self):
        context = {k: self.row[k] for k in benchmark.CONTEXT}

        def sample():
            return dict(data="PASS", state="PASS", writes=0, retries=1)

        result = benchmark.measure(sample, sample, 2, context)
        self.assertEqual(result["summary"]["retries"]["after"], 1)
        with self.assertRaises(ValueError):
            benchmark.measure(sample, sample, 2, dict(context, cache="cold"))
