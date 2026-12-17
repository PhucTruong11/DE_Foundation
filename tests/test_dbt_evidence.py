import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import dbt_evidence


MODEL = "model.shop.orders"
TEST = "test.shop.unique_orders.123"
EXPOSURE = "exposure.shop.report"


def result(key, status):
    return {"unique_id": key, "status": status}


class BuildEvidenceTests(unittest.TestCase):
    def setUp(self):
        meta = {"invocation_id": "run-a", "dbt_version": "1.12.3"}
        base = "https://schemas.getdbt.com/dbt/"
        self.manifest = {
            "metadata": dict(meta, dbt_schema_version=base + "manifest/v12.json"),
            "nodes": {
                MODEL: {"unique_id": MODEL, "resource_type": "model", "config": {"materialized": "view"}},
                TEST: {"unique_id": TEST, "resource_type": "test"},
            },
            "exposures": {EXPOSURE: {"unique_id": EXPOSURE, "resource_type": "exposure"}},
        }
        self.model = result(MODEL, "success")
        self.test = result(TEST, "pass")
        self.extra = result(EXPOSURE, "no-op")
        self.output = {
            "metadata": dict(meta, dbt_schema_version=base + "run-results/v6.json"),
            "args": {"which": "build"},
            "results": [self.model, self.test],
        }

    def check(self, **kwargs):
        return dbt_evidence.check(self.manifest, self.output, **kwargs)

    def test_inventory_scales_and_is_order_independent(self):
        self.assertEqual(self.check()["status"], "PASS")
        self.assertEqual(self.check(allow_noop=[EXPOSURE])["status"], "PASS")
        self.output["results"] = [self.extra, self.test, self.model]
        self.assertEqual(self.check()["status"], "FAIL")
        report = self.check(allow_noop=[EXPOSURE], invocation_id="run-a")
        self.assertEqual(report["status"], "PASS")
        self.assertEqual((report["models"], report["tests"], report["no_op"]), (1, 1, 1))
        self.manifest["exposures"].clear()
        self.assertEqual(self.check(allow_noop=[EXPOSURE])["status"], "FAIL")

    def test_count_only_and_broad_noop_filters_would_miss_errors(self):
        for problem, rows in {
            "same counts, wrong test": [self.model, result(TEST + "x", "pass")],
            "missing test": [self.model, self.extra],
            "missing model": [self.test, self.extra],
            "failed": [self.model, result(TEST, "fail")],
            "skipped": [result(MODEL, "skipped"), self.test],
            "duplicate test": [self.model, self.test, self.test],
            "duplicate exposure": [self.model, self.test, self.extra, self.extra],
            "unexpected exposure": [self.model, self.test, result(EXPOSURE + "x", "no-op")],
            "bad exposure status": [self.model, self.test, result(EXPOSURE, "error")],
        }.items():
            with self.subTest(problem=problem):
                self.output["results"] = rows
                self.assertEqual(self.check(allow_noop=[EXPOSURE])["status"], "FAIL")

    def test_old_pair_and_mixed_invocations(self):
        self.assertEqual(self.check(invocation_id="run-b")["status"], "FAIL")
        self.output["metadata"]["invocation_id"] = "run-b"
        self.assertEqual(self.check()["status"], "FAIL")

    def test_unsupported_artifacts_cannot_pass(self):
        self.output["args"]["which"] = "run"
        self.assertEqual(self.check()["status"], "NOT_RUN")
        self.output["args"]["which"] = "build"
        for materialization in ("ephemeral", None, " "):
            with self.subTest(materialization=materialization):
                self.manifest["nodes"][MODEL]["config"]["materialized"] = materialization
                self.assertEqual(self.check()["status"], "NOT_RUN")
        self.manifest["nodes"].clear()
        self.assertEqual(self.check()["status"], "NOT_RUN")

    def test_cli_codes_and_no_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "manifest.json").write_text(json.dumps(self.manifest))
            target = root / "run_results.json"
            self.output["results"][0]["message"] = "SECRET"
            good = json.dumps(self.output)
            duplicate = good.replace('"results":', '"results": [], "results":')
            for data, code in [(good, 0), (good.replace(TEST, "SECRET"), 1), ("{", 2), (duplicate, 2)]:
                target.write_text(data)
                proc = subprocess.run([sys.executable, dbt_evidence.__file__, root], capture_output=True)
                self.assertEqual(proc.returncode, code)
                self.assertEqual(json.loads(proc.stdout)["status"], ("PASS", "FAIL", "NOT_RUN")[code])
                self.assertNotIn(b"SECRET", proc.stdout + proc.stderr)
                self.assertEqual(target.read_text(), data)
