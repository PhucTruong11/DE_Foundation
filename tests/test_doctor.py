import json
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

    def test_lesson_search_and_validation(self):
        records = memory.lessons()
        self.assertEqual(
            [r["id"] for r in memory.find(records, "REPLAY", "laplaptech_pipeline")], ["lap-noop"]
        )
        bad = self.root / "bad.json"
        for rows in [[records[0]] * 2, [dict(records[0], evidence="../file")], [{"id": "x"}]]:
            bad.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                memory.lessons(bad)
