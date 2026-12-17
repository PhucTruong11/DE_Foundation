"""Kiểm thêm bằng oracle lặp từng ngày. Cùng chuỗi độ dài cho mọi bản cùng dự án."""
from datetime import UTC, datetime, timedelta, timezone
import json
from pathlib import Path
import random
import sys
from unittest.mock import patch
from contextlib import ExitStack

sys.path.insert(0, str(Path.cwd()))
stock = sys.argv[1] == "S"
with ExitStack() as stack:
    from verify import cli, valid
    for target in (["run", "connect", "atomic_write"] if stock else ["run_pipeline", "get_clickhouse_client"]):
        stack.enter_context(patch.object(cli, target, side_effect=AssertionError("offline")))
    stack.enter_context(patch("socket.socket.connect", side_effect=AssertionError("offline")))
    if stock:
        stack.enter_context(patch.object(cli.PipelineConfig, "load", side_effect=AssertionError("config")))
    rng = random.Random(20261217)
    failures = []
    for i in range(120):
        start = datetime(2024, 2, 20, tzinfo=UTC) + timedelta(hours=rng.randrange(240))
        step = timedelta(hours=1) if stock else timedelta(microseconds=1)
        if not stock:
            start += timedelta(microseconds=rng.randrange(1_000_000))
        end = start + timedelta(days=1 + i // 3) + (i % 3 - 1) * step
        cursor, stamps = start, []
        while cursor < end:
            stamps.append(cursor)
            cursor += timedelta(days=1)

        def view(value):
            minutes = 0 if stock else rng.choice([-480, 0, 330, 345, 420])
            return value.astimezone(timezone(timedelta(minutes=minutes))).isoformat()

        if not valid(view(start), view(end), len(stamps), stamps[-1].isoformat()):
            failures.append(i)
    print(json.dumps({"cases": 120, "failures": failures}))
