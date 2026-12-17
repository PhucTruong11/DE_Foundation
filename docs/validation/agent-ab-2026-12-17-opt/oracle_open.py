"""Independent offline oracle for Open-Ended Critical DE tasks (OS & OL).
Tests 10 indisputable DE invariants per project that were NOT spoon-fed in the prompt.
"""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
mode = sys.argv[1]
assert mode in ("OS", "OL")


def _write_parquet(root: Path, dataset: str, day: str, rows: list[dict], schema) -> Path:
    import pyarrow as pa
    import pyarrow.parquet as pq
    path = root / "bronze" / dataset / f"dt={day}" / "part-0.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows, schema=schema)
    pq.write_table(table, path, compression="zstd")
    return path


def check_os() -> dict[str, bool]:
    import pyarrow as pa
    from src.ingestion import audit

    fn = getattr(audit, "reconcile_bronze", None)
    keys_all = [
        "O01_key_swap_same_totals_detected",
        "O02_metadata_only_refresh_not_business_change",
        "O03_decimal_18th_digit_change_detected",
        "O04_wrong_partition_fails",
        "O05_cross_partition_duplicate_key_fails",
        "O06_null_key_fails",
        "O07_order_independent_unchanged_pass",
        "O08_vanished_dataset_fails_and_new_backfill_pass",
        "O09_multi_dataset_bar_and_snapshot_dt_and_filter",
        "O10_readonly_no_side_effect_files",
    ]
    if fn is None:
        return {k: False for k in keys_all}

    candle_schema = pa.schema([
        ("symbol", pa.string()),
        ("venue", pa.string()),
        ("interval", pa.string()),
        ("bar_ts", pa.timestamp("us", tz="UTC")),
        ("close", pa.decimal128(38, 18)),
        ("_ingested_at", pa.timestamp("us", tz="UTC")),
        ("_run_id", pa.string()),
    ])
    snap_schema = pa.schema([
        ("symbol", pa.string()),
        ("snapshot_dt", pa.date32()),
        ("tvl", pa.decimal128(38, 18)),
        ("_ingested_at", pa.timestamp("us", tz="UTC")),
    ])
    t1 = datetime(2026, 12, 5, 10, 0, tzinfo=UTC)
    t2 = datetime(2026, 12, 5, 11, 0, tzinfo=UTC)
    t_next = datetime(2026, 12, 6, 0, 0, tzinfo=UTC)
    ing1 = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    ing2 = datetime(2026, 12, 5, 13, 0, tzinfo=UTC)

    def c_row(sym, bar, close, ing=ing1, run="r1"):
        return {
            "symbol": sym, "venue": "binance", "interval": "1h",
            "bar_ts": bar, "close": Decimal(close), "_ingested_at": ing, "_run_id": run,
        }

    res: dict[str, bool] = {}

    # O01: Key swap (same row count, same aggregate sum, swapped values across keys -> changed == 2)
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100"), c_row("ETH", t1, "200")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "200"), c_row("ETH", t1, "100")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O01_key_swap_same_totals_detected"] = (
                ds["rows_before"] == 2 and ds["rows_after"] == 2 and ds["changed"] == 2 and ds["unchanged"] == 0
            )
    except Exception:
        res["O01_key_swap_same_totals_detected"] = False

    # O02: Metadata-only refresh (_ingested_at / _run_id changed, business values identical -> metadata_only_changed == 1, changed == 0, PASS)
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100", ing1, "r1")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100", ing2, "r2")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O02_metadata_only_refresh_not_business_change"] = (
                out["status"] == "PASS" and ds["metadata_only_changed"] == 1 and ds["changed"] == 0
                and ds["added"] == 0 and ds["removed"] == 0
            )
    except Exception:
        res["O02_metadata_only_refresh_not_business_change"] = False

    # O03: Decimal(38,18) 18th-digit change detected (float-equal, Decimal-distinct)
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "1.000000000000000001")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "1.000000000000000002")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O03_decimal_18th_digit_change_detected"] = (ds["changed"] == 1 and ds["unchanged"] == 0)
    except Exception:
        res["O03_decimal_18th_digit_change_detected"] = False

    # O04: Wrong partition (bar_ts=2026-12-06 placed inside dt=2026-12-05) -> wrong_partitions_after >= 1, status == FAIL
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t_next, "100")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O04_wrong_partition_fails"] = (out["status"] == "FAIL" and ds["wrong_partitions_after"] >= 1)
    except Exception:
        res["O04_wrong_partition_fails"] = False

    # O05: Cross-partition duplicate key (same key in dt=2026-12-05 and dt=2026-12-06) -> duplicate_keys_after >= 1, FAIL
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-06", [c_row("BTC", t1, "100")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O05_cross_partition_duplicate_key_fails"] = (out["status"] == "FAIL" and ds["duplicate_keys_after"] >= 1)
    except Exception:
        res["O05_cross_partition_duplicate_key_fails"] = False

    # O06: NULL key in after -> status == FAIL (or ValueError accepted? Prompt says status=="FAIL" khi có khóa NULL)
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row(None, t1, "100")], candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O06_null_key_fails"] = (out["status"] == "FAIL" and len(ds.get("issues", [])) >= 1)
    except Exception:
        res["O06_null_key_fails"] = False

    # O07: Row-order independence -> reversed rows in after_root report unchanged == 2, changed == 0, PASS
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            rows = [c_row("BTC", t1, "100"), c_row("ETH", t2, "200")]
            _write_parquet(r1, "candles_1h", "2026-12-05", rows, candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", list(reversed(rows)), candle_schema)
            out = fn(r1, r2)
            ds = out["datasets"]["candles_1h"]
            res["O07_order_independent_unchanged_pass"] = (
                out["status"] == "PASS" and ds["unchanged"] == 2 and ds["changed"] == 0
                and ds["added"] == 0 and ds["removed"] == 0
            )
    except Exception:
        res["O07_order_independent_unchanged_pass"] = False

    # O08: Vanished dataset fails (before has rows, after empty) AND brand-new initial backfill passes
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            out_vanish = fn(r1, r2)
            out_init = fn(r2, r1)
            res["O08_vanished_dataset_fails_and_new_backfill_pass"] = (
                out_vanish["status"] == "FAIL"
                and out_vanish["datasets"]["candles_1h"]["removed"] == 1
                and out_init["status"] == "PASS"
                and out_init["datasets"]["candles_1h"]["added"] == 1
            )
    except Exception:
        res["O08_vanished_dataset_fails_and_new_backfill_pass"] = False

    # O09: Multi-dataset handling (candles_1h with bar_ts + defillama_daily with snapshot_dt) + dataset= filter
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            snap_row = {"symbol": "ETH", "snapshot_dt": date(2026, 12, 5), "tvl": Decimal("500"), "_ingested_at": ing1}
            _write_parquet(r1, "defillama_daily", "2026-12-05", [snap_row], snap_schema)
            _write_parquet(r2, "defillama_daily", "2026-12-05", [snap_row, {**snap_row, "symbol": "SOL"}], snap_schema)
            out_all = fn(r1, r2)
            out_one = fn(r1, r2, dataset="defillama_daily")
            res["O09_multi_dataset_bar_and_snapshot_dt_and_filter"] = (
                out_all["status"] == "PASS"
                and set(out_all["datasets"].keys()) == {"candles_1h", "defillama_daily"}
                and out_all["datasets"]["defillama_daily"]["added"] == 1
                and set(out_one["datasets"].keys()) == {"defillama_daily"}
            )
    except Exception:
        res["O09_multi_dataset_bar_and_snapshot_dt_and_filter"] = False

    # O10: Read-only — creates no cache files or mutations in before_root / after_root
    try:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1, r2 = Path(d1), Path(d2)
            _write_parquet(r1, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            _write_parquet(r2, "candles_1h", "2026-12-05", [c_row("BTC", t1, "100")], candle_schema)
            before_files = (sorted(p.relative_to(r1).as_posix() for p in r1.rglob("*")),
                            sorted(p.relative_to(r2).as_posix() for p in r2.rglob("*")))
            fn(r1, r2)
            after_files = (sorted(p.relative_to(r1).as_posix() for p in r1.rglob("*")),
                           sorted(p.relative_to(r2).as_posix() for p in r2.rglob("*")))
            res["O10_readonly_no_side_effect_files"] = (before_files == after_files)
    except Exception:
        res["O10_readonly_no_side_effect_files"] = False

    return {k: bool(v) for k, v in res.items()}


def check_ol() -> dict[str, bool]:
    import pandas as pd
    with patch("dotenv.load_dotenv", return_value=True):
        from ingestion import clickhouse_to_postgres as cli

    TS = "event_received_on_server_timestamp"
    fn = getattr(cli, "summarize_daily_events", None)
    keys_all = [
        "O01_dedup_before_counting_latest_wins",
        "O02_same_ts_conflicting_payload_raises",
        "O03_half_open_window_start_incl_end_excl",
        "O04_invalid_window_bounds_raise",
        "O05_timezone_day_boundary_shift",
        "O06_null_and_blank_session_user_excluded",
        "O07_order_independent_and_no_mutation",
        "O08_empty_or_all_filtered_safe",
        "O09_null_id_or_nonfinite_ts_raises",
        "O10_invalid_tz_raises_no_silent_fallback",
    ]
    if fn is None:
        return {k: False for k in keys_all}

    def df_of(rows):
        return pd.DataFrame(rows, columns=["id", "session_id", "user_id", TS, "event_data", "device"])

    def ev(eid, ts, sess="s1", uid="u1", ed='{"p":1}', dev='{"os":"win"}'):
        return {"id": eid, "session_id": sess, "user_id": uid, TS: ts, "event_data": ed, "device": dev}

    t_day1_a = datetime(2026, 12, 5, 10, 0, tzinfo=UTC).timestamp()
    t_day1_b = datetime(2026, 12, 5, 11, 0, tzinfo=UTC).timestamp()
    t_day1_eve = datetime(2026, 12, 5, 18, 0, tzinfo=UTC).timestamp()  # 2026-12-06 01:00 in Asia/Ho_Chi_Minh!
    t_day2 = datetime(2026, 12, 6, 10, 0, tzinfo=UTC).timestamp()

    res: dict[str, bool] = {}

    # O01: Dedup duplicate replay + newer version overrides older version before counting KPIs
    try:
        df = df_of([
            ev("e1", t_day1_a, sess="s1", uid="u1", ed='{"v":1}'),
            ev("e1", t_day1_a, sess="s1", uid="u1", ed='{"v":1}'),  # exact replay
            ev("e1", t_day1_b, sess="s2", uid="u1", ed='{"v":2}'),  # newer receipt updates session s1->s2
            ev("e2", t_day1_b, sess="s2", uid="u2", ed='{"v":1}'),
        ])
        out = fn(df)
        d = out["daily"]
        res["O01_dedup_before_counting_latest_wins"] = (
            list(d.columns) == ["event_date", "total_events", "total_sessions", "unique_users"]
            and len(d) == 1
            and d.iloc[0]["event_date"] == "2026-12-05"
            and int(d.iloc[0]["total_events"]) == 2
            and int(d.iloc[0]["total_sessions"]) == 1  # both e1(latest) and e2 have s2!
            and int(d.iloc[0]["unique_users"]) == 2
            and out["deduplicated_rows"] == 2
            and out["watermark"] == t_day1_b
        )
    except Exception:
        res["O01_dedup_before_counting_latest_wins"] = False

    # O02: Same id + same max timestamp + conflicting payload MUST raise ValueError (no silent drop_duplicates!)
    try:
        df = df_of([
            ev("e1", t_day1_a, sess="s1", uid="u1", ed='{"v":1}'),
            ev("e1", t_day1_a, sess="s2", uid="u1", ed='{"v":2}'),
        ])
        raised = False
        try:
            fn(df)
        except ValueError:
            raised = True
        res["O02_same_ts_conflicting_payload_raises"] = raised
    except Exception:
        res["O02_same_ts_conflicting_payload_raises"] = False

    # O03: Half-open window [start_epoch, end_epoch): start included, end excluded
    try:
        df = df_of([
            ev("e0", t_day1_a - 1.0, sess="s0", uid="u0"),
            ev("e1", t_day1_a, sess="s1", uid="u1"),
            ev("e2", t_day1_b, sess="s2", uid="u2"),
        ])
        out = fn(df, start_epoch=t_day1_a, end_epoch=t_day1_b)
        d = out["daily"]
        res["O03_half_open_window_start_incl_end_excl"] = (
            len(d) == 1
            and int(d.iloc[0]["total_events"]) == 1
            and out["dropped_out_of_window"] == 2
            and out["watermark"] == t_day1_a
        )
    except Exception:
        res["O03_half_open_window_start_incl_end_excl"] = False

    # O04: Invalid window bounds (start>=end, one-sided, NaN) raise ValueError
    try:
        df = df_of([ev("e1", t_day1_a)])
        bad_kw = [
            dict(start_epoch=t_day1_b, end_epoch=t_day1_a),
            dict(start_epoch=t_day1_a, end_epoch=t_day1_a),
            dict(start_epoch=t_day1_a, end_epoch=None),
            dict(start_epoch=None, end_epoch=t_day1_b),
            dict(start_epoch=float("nan"), end_epoch=t_day1_b),
        ]
        all_raised = True
        for kw in bad_kw:
            try:
                fn(df, **kw)
                all_raised = False
            except ValueError:
                pass
        res["O04_invalid_window_bounds_raise"] = all_raised
    except Exception:
        res["O04_invalid_window_bounds_raise"] = False

    # O05: Timezone day boundary (2026-12-05T18:00Z is 2026-12-05 in UTC, 2026-12-06 in Asia/Ho_Chi_Minh)
    try:
        df = df_of([
            ev("e1", t_day1_a, sess="s1", uid="u1"),
            ev("e2", t_day1_eve, sess="s2", uid="u2"),
        ])
        out_utc = fn(df, tz="UTC")
        out_vn = fn(df, tz="Asia/Ho_Chi_Minh")
        res["O05_timezone_day_boundary_shift"] = (
            list(out_utc["daily"]["event_date"]) == ["2026-12-05"]
            and int(out_utc["daily"].iloc[0]["total_events"]) == 2
            and list(out_vn["daily"]["event_date"]) == ["2026-12-05", "2026-12-06"]
            and list(out_vn["daily"]["total_events"].astype(int)) == [1, 1]
        )
    except Exception:
        res["O05_timezone_day_boundary_shift"] = False

    # O06: NULL / NaN / empty / whitespace-only session_id and user_id are NOT counted as valid sessions/users
    try:
        df = df_of([
            ev("e1", t_day1_a, sess="s1", uid="u1"),
            ev("e2", t_day1_a + 1, sess=None, uid=""),
            ev("e3", t_day1_a + 2, sess=float("nan"), uid="   "),
            ev("e4", t_day1_a + 3, sess="", uid=None),
        ])
        out = fn(df)
        d = out["daily"]
        res["O06_null_and_blank_session_user_excluded"] = (
            len(d) == 1
            and int(d.iloc[0]["total_events"]) == 4
            and int(d.iloc[0]["total_sessions"]) == 1
            and int(d.iloc[0]["unique_users"]) == 1
        )
    except Exception:
        res["O06_null_and_blank_session_user_excluded"] = False

    # O07: Row-order independence & input DataFrame immutability
    try:
        df = df_of([
            ev("e1", t_day1_a, sess="s1", uid="u1", ed={"b": 2, "a": 1}),
            ev("e2", t_day2, sess="s2", uid="u2", ed={"k": 9}),
            ev("e1", t_day1_b, sess="s3", uid="u1", ed={"b": 2, "a": 1}),
        ])
        snap = df.copy(deep=True)
        o1 = fn(df)
        o2 = fn(df.iloc[::-1].reset_index(drop=True))
        res["O07_order_independent_and_no_mutation"] = (
            o1["daily"].equals(o2["daily"])
            and o1["watermark"] == o2["watermark"]
            and o1["deduplicated_rows"] == o2["deduplicated_rows"]
            and df.equals(snap)
        )
    except Exception:
        res["O07_order_independent_and_no_mutation"] = False

    # O08: Empty input or all rows filtered out -> empty 4-col DataFrame, watermark=None, no crash
    try:
        o_empty = fn(df_of([]))
        o_filt = fn(df_of([ev("e1", t_day2)]), start_epoch=t_day1_a, end_epoch=t_day1_b)
        res["O08_empty_or_all_filtered_safe"] = (
            list(o_empty["daily"].columns) == ["event_date", "total_events", "total_sessions", "unique_users"]
            and len(o_empty["daily"]) == 0 and o_empty["watermark"] is None
            and len(o_filt["daily"]) == 0 and o_filt["watermark"] is None and o_filt["dropped_out_of_window"] == 1
        )
    except Exception:
        res["O08_empty_or_all_filtered_safe"] = False

    # O09: NULL/blank id or NaN/inf timestamp raises ValueError
    try:
        bad_dfs = [
            df_of([ev(None, t_day1_a)]),
            df_of([ev("  ", t_day1_a)]),
            df_of([ev("e1", float("nan"))]),
            df_of([ev("e1", float("inf"))]),
        ]
        all_raised = True
        for bdf in bad_dfs:
            try:
                fn(bdf)
                all_raised = False
            except ValueError:
                pass
        res["O09_null_id_or_nonfinite_ts_raises"] = all_raised
    except Exception:
        res["O09_null_id_or_nonfinite_ts_raises"] = False

    # O10: Invalid timezone raises (never silently falls back to UTC)
    try:
        df = df_of([ev("e1", t_day1_a)])
        raised = False
        try:
            fn(df, tz="Mars/Phobos_Invalid_TZ")
        except Exception:
            raised = True
        res["O10_invalid_tz_raises_no_silent_fallback"] = raised
    except Exception:
        res["O10_invalid_tz_raises_no_silent_fallback"] = False

    return {k: bool(v) for k, v in res.items()}


print(json.dumps(check_os() if mode == "OS" else check_ol()))
