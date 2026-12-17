"""Đo test agent trên 6 thay đổi hành vi tại ranh giới main(). Chỉ dùng trên snapshot tin cậy, offline."""
import contextlib
from datetime import datetime, timedelta
from functools import partial
from importlib.machinery import SourceFileLoader
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
stock = sys.argv[1] == "S"
assert sys.argv[1] in {"S", "L"}
if stock:
    from src.ingestion import cli
else:
    from ingestion import clickhouse_to_postgres as cli
assert Path(cli.__file__).resolve().is_relative_to(Path.cwd())
mode = sys.argv[2]
assert mode in {"base", "control", "exact", "partial", "last", "format", "report", "normal"}
hit = 0


def substitute(original, *a, **kw):
    global hit
    supplied = a[0] if a else kw.get("argv")
    argv = list(sys.argv[1:] if supplied is None else supplied)
    if "--preview-backfill" not in argv:
        if mode == "normal":
            hit += 1
            return 0
        return original(*a, **kw)
    report = "--report" if stock else "--backfill-report"
    if mode == "report" and any(x == report or x.startswith(report + "=") for x in argv):
        hit += 1
        return 0
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = original(*a, **kw)
    if out.getvalue() and code == 0:
        data = json.loads(out.getvalue())
        start, end = [datetime.fromisoformat(data[key + "_utc"]) for key in ("start", "end")]
        rem = (end - start) % timedelta(days=1)
        if mode == "exact" and not rem:
            data["window_count"] += 1
        elif mode == "partial" and rem and end - start > timedelta(days=1):
            data["window_count"] -= 1
        elif mode == "last" and data["window_count"] > 1:
            data["last_start_utc"] = data["start_utc"]
        elif mode == "format":
            data["end_utc"] = end.isoformat(timespec="seconds")
        else:
            print(out.getvalue(), end="")
            return code
        hit += 1
        print(json.dumps(data))
    else:
        print(out.getvalue(), end="")
    return code


execute = SourceFileLoader.exec_module


def execute_test_module(loader, module):
    # Một số test nạp lại module để cô lập lúc đọc dotenv. Gắn biến thể cho cả lần nạp đó.
    execute(loader, module)
    if mode != "base" and Path(loader.path).resolve() == Path(cli.__file__).resolve():
        module.main = partial(substitute, module.main)


if mode != "base":
    cli.main = partial(substitute, cli.main)
with (patch("socket.socket.connect", side_effect=AssertionError("network disabled")),
      patch.object(SourceFileLoader, "exec_module", execute_test_module)):
    if stock:
        import pytest

        class Outcomes:
            def __init__(self):
                self.failure = self.error = self.skip = self.ok = 0
            def pytest_runtest_logreport(self, report):
                if report.failed and report.when == "call":
                    msg = str(report.longrepr)
                    if "AssertionError" in msg or "E       assert " in msg or "DID NOT RAISE" in msg or "E       Failed:" in msg:
                        self.failure += 1
                    else:
                        self.error += 1
                elif report.failed:
                    self.error += 1
                elif report.skipped:
                    self.skip += 1
                elif report.when == "call":
                    self.ok += 1

        stats = Outcomes()
        code = pytest.main(["-p", "no:cacheprovider", "-q", "tests/unit/test_preview_backfill.py"], plugins=[stats])
        ok, fails, errors, skip = stats.ok, stats.failure, stats.error, stats.skip
        if code not in (0, 1) or (code and not fails + errors):
            errors += 1
    else:
        class Outcomes(unittest.TextTestResult):
            passed = 0

            def addSuccess(self, test):
                self.passed += 1
                super().addSuccess(test)

        suite = unittest.defaultTestLoader.discover("tests", pattern="test_preview_backfill.py")
        result = unittest.TextTestRunner(resultclass=Outcomes).run(suite)
        fails, errors, skip = len(result.failures), len(result.errors), len(result.skipped)
        ok = result.passed
    print("MEASURE " + json.dumps(dict(passed=ok, failed=fails, errors=errors, skipped=skip, activated=hit)))
