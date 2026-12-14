from pathlib import Path
import unittest

from tools import mutation, replay, route


class RouterTests(unittest.TestCase):
    def test_routes_are_portable_and_bounded(self):
        root = Path(__file__).resolve().parents[1]
        for topic in route.TOPICS:
            result = route.route("không in SECRET", topic=topic)
            self.assertTrue((root / result["skill"]).is_file())
            self.assertNotIn("SECRET", result["prompt"])
            self.assertLess(len(result["prompt"].encode()), 1800)
        self.assertEqual(route.route("chi phí token")["topic"], "context")
        self.assertEqual(route.route("review GitHub", topic="git")["topic"], "git")
        self.assertEqual(route.route("dashboard KPI")["topic"], "discovery")

    def test_replay_uses_only_relevant_examples(self):
        candle = route.route("REVIEW replay nến")["prompt"]
        event = route.route("review backfill payload")["prompt"]
        self.assertIn("float", candle)
        self.assertNotIn("JSON", candle)
        self.assertIn("JSON", event)
        self.assertNotIn("float", event)
        for tag in replay.RISKS:
            for prompt in (event, candle):
                self.assertIn("[" + tag + "]", prompt)
        self.assertNotIn("[stale]", route.route("review API")["prompt"])

    def test_missing_key_policy_requires_contract(self):
        prompt = route.route("Replay nến, mọi dòng đủ các trường, key (symbol, bar_ts)")["prompt"]
        self.assertNotIn("khóa thiếu", prompt)
        self.assertIn("đúng hợp đồng", prompt)
        self.assertIn("khóa thiếu", route.route("Replay event, id trống gây lỗi")["prompt"])


class ReplayTests(unittest.TestCase):
    def test_profiles_kill_each_fault_and_link_findings(self):
        for kind in ("candle", "event"):
            report = replay.check(kind, findings=["[stale] bản cũ", "[key] [value] sai"])
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["detected"], len(replay.RISKS))
            links = report["findings"]
            self.assertEqual([r["finding"] for r in links], [1, 2, 2])
            self.assertTrue(any(name.endswith("test_stale_only") for name in links[0]["tests"]))
            self.assertTrue(any(name.endswith("test_value") for name in links[-1]["tests"]))

    def test_unmapped_finding_not_passed(self):
        result = replay.check("event", findings=["nội dung thiếu mã", "[unknown] khác"])
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual([r["status"] for r in result["findings"]], ["UNMAPPED"] * 2)

    def test_bad_candidate_is_not_a_pass(self):
        result = replay.check("candle", candidate=replay.implementation("candle", "stale"))
        self.assertEqual(result["status"], "FAIL")

    def test_survivor_is_a_gap(self):
        def weak_suite(fn):
            class Smoke(unittest.TestCase):
                def test_empty(self):
                    self.assertEqual(fn({}, [], None, 3600), ({}, None, 0, set()))

            return unittest.defaultTestLoader.loadTestsFromTestCase(Smoke)

        report = replay.check("candle", weak_suite, ["[stale] bản cũ"])
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(report["detected"], 0)
        self.assertEqual(report["findings"][0]["status"], "SURVIVED")

    def test_no_tests_skips_errors_or_wrong_oracle_do_not_count(self):
        def suite(fn):
            class Check(unittest.TestCase):
                def test_value(self):
                    with self.subTest(case="control"):
                        self.assertEqual(fn(), 1)

            return unittest.defaultTestLoader.loadTestsFromTestCase(Check)

        def skipped():
            raise unittest.SkipTest("fixture absent")

        for ref in (lambda: 2, skipped, lambda: 1 / 0):
            self.assertEqual(mutation.audit(suite, ref, {"v": lambda: 0})["status"], "NOT_RUN")
        result = mutation.audit(
            suite, lambda: 1, {"bad": lambda: 0, "error": lambda: 1 / 0, "skip": skipped}
        )
        self.assertEqual(result["status"], "NOT_RUN")
        self.assertEqual(result["detected"], 1)
        self.assertTrue(result["matrix"]["bad"]["tests"])
        self.assertEqual(result["matrix"]["error"]["status"], "INVALID")

        def empty(fn):
            return unittest.TestSuite()

        self.assertEqual(mutation.audit(empty, lambda: 1, {"v": lambda: 0})["status"], "NOT_RUN")
