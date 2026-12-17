import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import adopt, doctor, memory


class ProjectTests(unittest.TestCase):
    def setUp(self):
        parent = adopt.ROOT / "tmp"
        parent.mkdir(exist_ok=True)
        tmp = TemporaryDirectory(dir=parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for name, _, content in adopt.plan(self.root, ["agents"], False):
            (self.root / name).write_bytes(content)

    def test_git_and_local_are_separate(self):
        (self.root / "README.md").write_text("sample OHLCV dbt DuckDB")
        (self.root / ".env").write_text("SECRET_DO_NOT_EMIT ClickHouse")
        with patch.object(doctor, "git", return_value=""):
            local = doctor.diagnose(self.root)
            self.assertEqual(local["status"], "PASS")
            self.assertIn("stock-watermark", local["lessons"])
            self.assertNotIn("SECRET_DO_NOT_EMIT", json.dumps(local))
            self.assertNotIn("ClickHouse", local["signals"]["stack"])
            self.assertEqual(doctor.diagnose(self.root, strict=True)["status"], "FAIL")
            self.assertEqual(doctor.diagnose(self.root, ["agents", "claude"])["status"], "FAIL")
        (self.root / "AGENTS.md").write_text(adopt.MARKER + "changed")
        self.assertEqual(doctor.diagnose(self.root)["agents"]["agents"], "drift")

    def test_copy_must_include_fixtures_for_strict_check(self):
        for name, _, content in adopt.plan(self.root, ["agents"], True):
            dest = self.root / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(content)
        with patch.object(
            doctor, "git", side_effect=lambda root, *args: "AGENTS.md" if args[0] == "ls-tree" else ""
        ):
            status = doctor.diagnose(self.root, strict=True)
        self.assertEqual(status["agents"]["agents"], "copy")
        self.assertEqual(status["status"], "FAIL")
        self.assertTrue(any("expected.csv" in m for m in status["warnings"]))

    def test_lesson_lifecycle(self):
        row = memory.lessons()[0]
        for field, bad in (("status", "ok"), ("risk", "water mark"), ("counterexample", " "),
                           ("revision", "HEAD"), ("test", "../bad"), ("evidence", "D:/bad")):
            path = self.root / "invalid.json"
            path.write_text(json.dumps([{**row, field: bad}]))
            with self.assertRaises(ValueError):
                memory.lessons(path)
        records = [dict(row, status=s, id=s) for s in memory.STATUSES]
        self.assertEqual(list(memory.find(records)), [row for row in records if row["status"] == "verified"])
        self.assertEqual(len(list(memory.find(records, status=None))), 3)
        for status in memory.STATUSES:
            self.assertEqual([r["id"] for r in memory.find(records, status=status)], [status])
        (self.root / "README.md").write_text("OHLCV")
        with patch.object(memory, "lessons", return_value=records):
            result = doctor.diagnose(self.root)
        self.assertEqual(result["lessons"], ["verified"])
        self.assertEqual(result["lesson_conditions"]["verified"]["exclude"], row["exclude"])

    def test_memory_cli(self):
        cmd = [sys.executable, str(adopt.ROOT / "tools/memory.py")]
        records = memory.lessons()
        for flags, expected in [
            (["--risk", "watermark_regression"], list(memory.find(records, risk="watermark_regression"))),
            (["--status", "deprecated"], list(memory.find(records, status="deprecated"))),
            (["--all"], records),
        ]:
            result = subprocess.run(cmd + flags, capture_output=True)
            self.assertEqual(result.returncode, int(not expected))
            self.assertEqual(json.loads(result.stdout), expected)

    def test_lesson_search_and_validation(self):
        records = memory.lessons()
        self.assertEqual(
            [r["id"] for r in memory.find(records, "REPLAY", "laplaptech_pipeline",
                                          risk="replay_noop_write")], ["lap-noop"]
        )
        bad = self.root / "bad.json"
        for rows in [[records[0]] * 2, [dict(records[0], evidence="../file")], [{"id": "x"}]]:
            bad.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                memory.lessons(bad)

    def test_lessons_transfer_only_with_relevant_stack_or_domain(self):
        readme = self.root / "README.md"
        readme.write_text("Python PostgreSQL")
        generic = doctor.diagnose(self.root)["lessons"]
        self.assertNotIn("lap-retry", generic)
        self.assertNotIn("lap-dbt-build", generic)
        readme.write_text("Airflow")
        result = doctor.diagnose(self.root)
        self.assertIn("lap-retry", result["lessons"])
        self.assertNotIn("lap-dbt-build", result["lessons"])
        readme.write_text("warehouse")
        (self.root / "dbt_project.yml").write_text("name: shop")
        result = doctor.diagnose(self.root)
        self.assertIn("lap-dbt-build", result["lessons"])
        self.assertNotIn("lap-retry", result["lessons"])
        self.assertNotIn("stock-watermark", result["lessons"])
        self.assertTrue(result["lesson_conditions"]["lap-dbt-build"]["exclude"])
        self.assertEqual(result["runtime"], "NOT_RUN")

    def test_discovery_reuses_router_domains_without_echoing_readme(self):
        (self.root / "README.md").write_text(
            "Healthcare, social media, e-commerce, funnel. SECRET_DATA. Payments/Meme docs/hotel/guide.md"
        )
        signals = doctor.signals(self.root)
        self.assertTrue({"healthcare", "social", "ecommerce", "events"} <= set(signals["domains"]))
        self.assertIn("domains/cases.md#healthcare", signals["domain_guides"])
        self.assertNotIn("payments", signals["domains"])
        self.assertNotIn("hospitality", signals["domains"])
        self.assertNotIn("SECRET_DATA", str(signals))

    def test_laplaptech_lesson_lookup(self):
        for query, lesson in (("dbt no-op", "lap-dbt-build"), ("atomic gold", "lap-publish"),
                              ("streaming", "lap-stream"), ("cache parse", "lap-cache"),
                              ("retry DAG", "lap-retry"), ("parallel", "lap-parallel"),
                              ("freshness", "lap-today")):
            with self.subTest(query=query):
                hits = memory.find(memory.lessons(), query, "laplaptech_pipeline")
                self.assertIn(lesson, [r["id"] for r in hits])
