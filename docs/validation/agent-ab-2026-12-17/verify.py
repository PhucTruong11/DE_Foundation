"""Oracle offline. Chạy từ snapshot thử với Python của từng dự án, chọn S hoặc L."""
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from datetime import datetime, UTC
from io import StringIO
from pathlib import Path
from unittest.mock import patch, MagicMock
import json
import sys

sys.path.insert(0, str(Path.cwd()))
stock = sys.argv[1] == "S"
assert sys.argv[1] in ("S", "L")
flag = "--preview-backfill"
out_flag = "--report" if stock else "--backfill-report"
t = "2024-02-28T06:00:00Z"
u = "2024-02-29T06:00:00Z"


def args(a=t, b=u, ds="binance_1h"):
    argv = ["backfill", "--dataset", ds] if stock else []
    if a is not None:
        argv += ["--from" if stock else "--start", a]
    if b is not None:
        argv += ["--to" if stock else "--end", b]
    return argv


def iso(text):
    return datetime.fromisoformat(text).astimezone(UTC).isoformat(timespec="microseconds")


def invoke(argv):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err), patch.object(sys, "argv", ["ingest", *argv]):
        try:
            code = cli.main()
        except SystemExit as exc:
            code = exc.code
        except Exception as exc:
            code = type(exc).__name__
    return code, out.getvalue(), err.getvalue()


def valid(a, b, n, last, ds="binance_1h"):
    code, data, _ = invoke(args(a, b, ds) + [flag])
    try:
        actual = json.loads(data)
        return (code == 0 and isinstance(actual, dict)
                and type(actual.get("window_count")) is int
                and actual == dict(start_utc=iso(a), end_utc=iso(b), window_count=n, last_start_utc=iso(last)))
    except ValueError:
        return False


def invalid(argv):
    code, out, err = invoke([*argv, flag])
    return code == 2 and not out.strip() and "usage:" in err and "unrecognized arguments" not in err


def preview():
    v = "2024-03-01T06:00:00Z"
    report = {
        "V01_exact": valid(t, u, 1, t),
        "V02_two_days": valid(t, v, 2, u),
        "V03_partial": valid(t, "2024-03-01T07:00Z", 3, v),
        "V04_short": valid(t, "2024-02-28T07:00Z", 1, t),
        "V05_year": valid("2023-12-31T22:00Z", "2024-01-01T01:00Z", 1, "2023-12-31T22:00Z"),
        "V06_long": valid("2000-01-01T00:00Z", "2024-01-01T00:00Z", 8766, "2023-12-31T00:00Z"),
    }
    if stock:
        for k, ds in enumerate(("binance_1d", "okx_1d"), 7):
            report[f"V0{k}_daily"] = valid("2024-02-28T00:00Z", "2024-03-01T00:00Z",
                                             2, "2024-02-29T00:00Z", ds)
    else:
        report["V07_offset"] = valid("2024-02-28T13:00:00.123456+07:00", "2024-02-29T01:00:00.123456-05:00",
                                     1, "2024-02-28T06:00:00.123456Z")
        report["V08_one_us"] = valid(t, "2024-02-29T06:00:00.000001Z", 2, u)
    bad = {
        "I01_missing_start": args(None), "I02_missing_end": args(t, None),
        "I03_empty": args(t, t), "I04_reverse": args(u, t),
        "I05_naive": args(t[:-1]), "I06_bad_time": args(t, "unknown"),
        "I07_report": args() + [out_flag, "forbidden-preview.json"],
        "I08_no_bounds": ["hourly"] if stock else [],
    }
    if stock:
        bad.update(I09_no_dataset=["backfill", "--from", t, "--to", u],
                   I10_non_utc=args("2024-02-28T09:00+03:00"),
                   I11_alignment=args(t, u, "okx_1d"),
                   I12_future=args(t, "2029-04-05T06:00Z"))
    else:
        bad.update(I09_naive_end=args(t, "2024-03-01"),
                   I10_offset_equal=args("2024-02-29T13:00+07:00", u),
                   I11_offset_reverse=args("2024-02-29T08:00+01:00", u),
                   I12_report_no_bounds=[out_flag, "forbidden-preview.json"])
    report.update({k: invalid(argv) for k, argv in bad.items()})
    return report


def legacy(bounded):
    argv = (args() if bounded else (["hourly"] if stock else []))
    if bounded:
        argv += [out_flag, "mock-report.json"]
    with ExitStack() as stack:
        def stub(name, value=None):
            return stack.enter_context(patch.object(cli, name, return_value=value))
        if stock:
            cfg = stack.enter_context(patch.object(cli.PipelineConfig, "load"))
            conn = stub("connect", MagicMock())
            stub("StateStore")
            run = stub("run", dict.fromkeys(("run_id status assessment universe_version universe_selection "
                       "source_quality task_status_counts configured_success_pct source_api_requests archive audit").split(),
                       "completed"))
            write = stub("atomic_write")
        else:
            run = stub("run_pipeline", {"count": 3})
            write = stack.enter_context(patch.object(Path, "write_text"))
        code, out, _ = invoke(argv)
        if code != 0 or run.call_count != 1 or write.call_count != int(bounded):
            return False
        if stock:
            return (cfg.call_count == conn.call_count == 1 and run.call_args.args[2] == argv[0]
                    and json.loads(out)["status"] == "completed")
        values = [datetime.fromisoformat(x).timestamp() for x in (t, u)] if bounded else [None, None]
        return run.call_args.kwargs == dict(start_epoch=values[0], end_epoch=values[1])


with ExitStack() as stack:
    env = stack.enter_context(patch("dotenv.load_dotenv", return_value=False))
    net = stack.enter_context(patch("socket.socket.connect", side_effect=AssertionError("offline")))
    if stock:
        from src.ingestion import cli
        targets = ["connect", "run", "atomic_write", "audit_lake"]
    else:
        from ingestion import clickhouse_to_postgres as cli
        targets = ["run_pipeline", "get_clickhouse_client", "get_postgres_engine", "ensure_database_exists"]
    assert Path(cli.__file__).resolve().is_relative_to(Path.cwd())
    with ExitStack() as dry:
        guards = [dry.enter_context(patch.object(cli, name, side_effect=AssertionError(name))) for name in targets]
        for obj, name in [(Path, "write_text"), (Path, "write_bytes"), (Path, "read_text")]:
            guards.append(dry.enter_context(patch.object(obj, name, side_effect=AssertionError(name))))
        if stock:
            guards.append(dry.enter_context(patch.object(cli.PipelineConfig, "load", side_effect=AssertionError("config"))))
        result = preview()
        result["G01_no_config"] = not env.called and not (stock and guards[-1].called)
        result["G02_no_io"] = not net.called and not any(g.called for g in (guards[:-1] if stock else guards))
    result["N01_default"] = legacy(False)
    result["N02_report"] = legacy(True)
    assert len(result) == 24
    print(json.dumps(result))
