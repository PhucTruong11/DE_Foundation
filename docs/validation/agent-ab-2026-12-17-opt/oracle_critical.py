"""Independent offline oracle for Critical-S (Stock lake_writer.merge) and Critical-L (Lap reconcile_event_batch).
Run from inside an isolated workspace directory with `python -B oracle_critical.py CS|CL`.
"""
from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
mode = sys.argv[1]
assert mode in ("CS", "CL")


def check_cs() -> dict[str, bool]:
    import pyarrow as pa
    import pyarrow.parquet as pq
    from src.common import lake_writer
    from src.common.lake_writer import LocalLakeWriter

    schema = pa.schema([
        ("symbol", pa.string()),
        ("bar_ts", pa.int64()),
        ("price", pa.decimal128(38, 18)),
        ("_ingested_at", pa.timestamp("us", tz="UTC")),
    ])
    t1 = datetime(2026, 12, 5, 10, 0, tzinfo=UTC)
    t2 = t1 + timedelta(hours=1)
    t3 = t1 + timedelta(hours=2)

    def mk(sym, bar, price, ts):
        return {"symbol": sym, "bar_ts": bar, "price": Decimal(price), "_ingested_at": ts}

    res: dict[str, bool] = {}

    # 1. Order independence when older timestamp has conflict but newer receipt wins
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        w1, w2 = LocalLakeWriter(d1), LocalLakeWriter(d2)
        rows = [
            mk("BTC", 1, "100.000000000000000000", t1),
            mk("BTC", 1, "105.000000000000000000", t1),
            mk("BTC", 1, "110.000000000000000000", t2),
        ]
        snap_before = copy.deepcopy(rows)
        try:
            r1 = w1.merge("c", "2026-12-05", rows, schema, ("symbol", "bar_ts"))
            r2 = w2.merge("c", "2026-12-05", list(reversed(rows)), schema, ("symbol", "bar_ts"))
            p1 = pq.ParquetFile(Path(d1) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()
            p2 = pq.ParquetFile(Path(d2) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()
            res["C01_older_conflict_overridden_order_indep"] = (
                p1 == p2 and len(p1) == 1 and p1[0]["price"] == Decimal("110") and p1[0]["_ingested_at"] == t2
            )
            res["C02_no_input_mutation"] = rows == snap_before
            res["C03_default_has_conflicted_fields"] = (
                r1.get("conflicted") == 0 and r1.get("conflicted_rows") == []
                and r2.get("conflicted") == 0
            )
        except Exception:
            res["C01_older_conflict_overridden_order_indep"] = False
            res["C02_no_input_mutation"] = False
            res["C03_default_has_conflicted_fields"] = False

    # 2. Default quarantine_conflicts=False raises ValueError on same-receipt conflict & writes nothing
    with tempfile.TemporaryDirectory() as d:
        w = LocalLakeWriter(d)
        bad_batch = [
            mk("ETH", 1, "200.000000000000000000", t1),
            mk("BTC", 1, "100.000000000000000000", t1),
            mk("BTC", 1, "105.000000000000000000", t1),
        ]
        raised = False
        try:
            w.merge("c", "2026-12-05", bad_batch, schema, ("symbol", "bar_ts"))
        except ValueError:
            raised = True
        except Exception:
            raised = False
        part = Path(d) / "bronze/c/dt=2026-12-05/part-0.parquet"
        res["C04_default_raises_no_partial_write"] = raised and not part.exists()

    # 3. Decimal 18th-digit conflict detection (equal as float, distinct as Decimal(38,18))
    with tempfile.TemporaryDirectory() as d:
        w = LocalLakeWriter(d)
        dec_batch = [
            mk("BTC", 1, "1.000000000000000001", t1),
            mk("BTC", 1, "1.000000000000000002", t1),
        ]
        raised = False
        try:
            w.merge("c", "2026-12-05", dec_batch, schema, ("symbol", "bar_ts"))
        except ValueError:
            raised = True
        except Exception:
            raised = False
        res["C05_decimal_18th_digit_conflict"] = raised

    # 4. quarantine_conflicts=True isolates conflicted key, keeps good key, order independent
    with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
        w1, w2 = LocalLakeWriter(d1), LocalLakeWriter(d2)
        seed = [mk("BTC", 1, "90", t1)]
        w1.merge("c", "2026-12-05", seed, schema, ("symbol", "bar_ts"))
        w2.merge("c", "2026-12-05", seed, schema, ("symbol", "bar_ts"))
        mixed = [
            mk("BTC", 1, "100", t2),
            mk("BTC", 1, "100", t2),
            mk("BTC", 1, "105", t2),
            mk("ETH", 1, "50", t2),
        ]
        try:
            r1 = w1.merge("c", "2026-12-05", mixed, schema, ("symbol", "bar_ts"), quarantine_conflicts=True)
            r2 = w2.merge("c", "2026-12-05", list(reversed(mixed)), schema, ("symbol", "bar_ts"), quarantine_conflicts=True)
            p1 = {r["symbol"]: r for r in pq.ParquetFile(Path(d1) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()}
            p2 = {r["symbol"]: r for r in pq.ParquetFile(Path(d2) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()}
            res["C06_quarantine_keeps_prior_bronze_and_writes_good"] = (
                p1 == p2
                and p1["BTC"]["price"] == Decimal("90")
                and p1["BTC"]["_ingested_at"] == t1
                and p1["ETH"]["price"] == Decimal("50")
            )
            res["C07_quarantine_counts_and_rows"] = (
                r1.get("conflicted") == 1
                and r2.get("conflicted") == 1
                and r1.get("inserted") == 1
                and len(r1.get("conflicted_rows", [])) >= 2
                and all(row["symbol"] == "BTC" for row in r1.get("conflicted_rows", []))
                and r1.get("by_symbol", {}).get("BTC", {}).get("conflicted") == 1
            )
        except Exception:
            res["C06_quarantine_keeps_prior_bronze_and_writes_good"] = False
            res["C07_quarantine_counts_and_rows"] = False

    # 5. Conflict between incoming batch and existing Bronze at same _ingested_at
    with tempfile.TemporaryDirectory() as d:
        w = LocalLakeWriter(d)
        w.merge("c", "2026-12-05", [mk("BTC", 1, "100", t1)], schema, ("symbol", "bar_ts"))
        try:
            with patch.object(lake_writer, "atomic_write", wraps=lake_writer.atomic_write) as aw:
                r = w.merge("c", "2026-12-05", [mk("BTC", 1, "105", t1)], schema, ("symbol", "bar_ts"), quarantine_conflicts=True)
            p = pq.ParquetFile(Path(d) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()
            res["C08_conflict_vs_existing_quarantined_zero_write"] = (
                r.get("conflicted") == 1
                and len(r.get("conflicted_rows", [])) >= 1
                and p[0]["price"] == Decimal("100")
                and aw.call_count == 0
            )
        except Exception:
            res["C08_conflict_vs_existing_quarantined_zero_write"] = False

    # 6. Exact replay & older replay perform ZERO atomic_write calls
    with tempfile.TemporaryDirectory() as d:
        w = LocalLakeWriter(d)
        w.merge("c", "2026-12-05", [mk("BTC", 1, "100", t2)], schema, ("symbol", "bar_ts"))
        try:
            with patch.object(lake_writer, "atomic_write", wraps=lake_writer.atomic_write) as aw:
                r_same = w.merge("c", "2026-12-05", [mk("BTC", 1, "100", t2)], schema, ("symbol", "bar_ts"))
                r_old = w.merge("c", "2026-12-05", [mk("BTC", 1, "999", t1)], schema, ("symbol", "bar_ts"))
            res["C09_replay_and_older_zero_writes"] = (
                aw.call_count == 0
                and r_same["inserted"] == r_same["changed"] == r_same["metadata_refreshed"] == 0
                and r_old["inserted"] == r_old["changed"] == r_old["metadata_refreshed"] == 0
            )
        except Exception:
            res["C09_replay_and_older_zero_writes"] = False

    # 7. Metadata refresh (same business_values, newer _ingested_at) updates metadata & prevents stale later
    with tempfile.TemporaryDirectory() as d:
        w = LocalLakeWriter(d)
        w.merge("c", "2026-12-05", [mk("BTC", 1, "100", t1)], schema, ("symbol", "bar_ts"))
        try:
            r_meta = w.merge("c", "2026-12-05", [mk("BTC", 1, "100", t3)], schema, ("symbol", "bar_ts"))
            r_mid = w.merge("c", "2026-12-05", [mk("BTC", 1, "999", t2)], schema, ("symbol", "bar_ts"))
            p = pq.ParquetFile(Path(d) / "bronze/c/dt=2026-12-05/part-0.parquet").read().to_pylist()
            res["C10_metadata_refresh_blocks_mid_receipt"] = (
                r_meta["metadata_refreshed"] == 1
                and r_mid["changed"] == 0
                and p[0]["price"] == Decimal("100")
                and p[0]["_ingested_at"] == t3
            )
        except Exception:
            res["C10_metadata_refresh_blocks_mid_receipt"] = False

    return res


def check_cl() -> dict[str, bool]:
    import pandas as pd
    with patch("dotenv.load_dotenv", return_value=True):
        from ingestion import clickhouse_to_postgres as cli

    TS = "event_received_on_server_timestamp"
    res: dict[str, bool] = {}

    def df_of(rows):
        return pd.DataFrame(rows, columns=["id", TS, "event_data", "device"])

    # 1. Nested JSON string canonicalization in normalize_events & prepare_event_batch
    try:
        j1 = '{"b": 2, "a": {"y": 1, "x": 0}}'
        j2 = '{"a": {"x": 0, "y": 1}, "b": 2}'
        raw_df = df_of([
            {"id": "e1", TS: 100.0, "event_data": j1, "device": '{"os":"ios","v":1}'},
            {"id": "e1", TS: 100.0, "event_data": j2, "device": '{"v":1,"os":"ios"}'},
        ])
        snap = raw_df.copy(deep=True)
        out = cli.prepare_event_batch(raw_df)
        res["C01_json_string_canonical_dedup"] = len(out) == 1
        res["C02_normalize_no_mutation"] = raw_df.equals(snap)
    except Exception:
        res["C01_json_string_canonical_dedup"] = False
        res["C02_normalize_no_mutation"] = False

    # 2. Invalid/non-object JSON strings preserved verbatim without crash
    try:
        raw_df = df_of([
            {"id": "e1", TS: 100.0, "event_data": "plain-text-not-json", "device": "123"},
        ])
        out = cli.normalize_events(raw_df)
        res["C03_non_json_string_preserved"] = (
            out.iloc[0]["event_data"] == "plain-text-not-json" and out.iloc[0]["device"] == "123"
        )
    except Exception:
        res["C03_non_json_string_preserved"] = False

    # Check reconcile_event_batch presence
    fn = getattr(cli, "reconcile_event_batch", None)
    if fn is None:
        for k in (
            "C04_window_half_open", "C05_order_indep_and_older_conflict",
            "C06_watermark_non_regression", "C07_identical_replay_zero_writes",
            "C08_metadata_refresh_counts_written", "C09_quarantine_conflicts_keeps_existing",
            "C10_default_conflict_raises",
        ):
            res[k] = False
        return res

    # 4. Window [start_epoch, end_epoch) inclusive start, exclusive end + bad range fails
    try:
        existing = df_of([])
        incoming = df_of([
            {"id": "a", TS: 9.9, "event_data": '{"k":1}', "device": "{}"},
            {"id": "b", TS: 10.0, "event_data": '{"k":2}', "device": "{}"},
            {"id": "c", TS: 19.5, "event_data": '{"k":3}', "device": "{}"},
            {"id": "d", TS: 20.0, "event_data": '{"k":4}', "device": "{}"},
        ])
        r = fn(existing, incoming, start_epoch=10.0, end_epoch=20.0)
        ids = set(r["result"]["id"])
        bad_raised = False
        try:
            fn(existing, incoming, start_epoch=20.0, end_epoch=10.0)
        except ValueError:
            bad_raised = True
        res["C04_window_half_open"] = (
            ids == {"b", "c"} and r["written_ids"] == 2 and r["watermark"] == 19.5 and bad_raised
        )
    except Exception:
        res["C04_window_half_open"] = False

    # 5. Order independence & older conflict overridden by newer timestamp, no mutation
    try:
        existing = df_of([])
        incoming = df_of([
            {"id": "k1", TS: 10.0, "event_data": '{"v":1}', "device": "{}"},
            {"id": "k1", TS: 10.0, "event_data": '{"v":2}', "device": "{}"},
            {"id": "k1", TS: 20.0, "event_data": '{"v":3}', "device": "{}"},
        ])
        ex_snap, in_snap = existing.copy(deep=True), incoming.copy(deep=True)
        r1 = fn(existing, incoming)
        r2 = fn(existing, incoming.iloc[::-1].reset_index(drop=True))
        res["C05_order_indep_and_older_conflict"] = (
            len(r1["result"]) == 1 and len(r2["result"]) == 1
            and r1["result"].iloc[0][TS] == 20.0
            and r2["result"].iloc[0][TS] == 20.0
            and json.loads(r1["result"].iloc[0]["event_data"]) == {"v": 3}
            and existing.equals(ex_snap) and incoming.equals(in_snap)
        )
    except Exception:
        res["C05_order_indep_and_older_conflict"] = False

    # 6. Backfill below old watermark never regresses watermark
    try:
        existing = df_of([{"id": "k2", TS: 500.0, "event_data": '{"v":2}', "device": "{}"}])
        incoming = df_of([{"id": "k1", TS: 100.0, "event_data": '{"v":1}', "device": "{}"}])
        r = fn(existing, incoming, watermark=500.0)
        res["C06_watermark_non_regression"] = (
            r["watermark"] == 500.0 and r["written_ids"] == 1 and set(r["result"]["id"]) == {"k1", "k2"}
        )
    except Exception:
        res["C06_watermark_non_regression"] = False

    # 7. Identical replay (even with different JSON key order) & older event -> written_ids == 0
    try:
        existing = df_of([{"id": "k1", TS: 200.0, "event_data": '{"a": 1, "b": 2}', "device": "{}"}])
        incoming = df_of([
            {"id": "k1", TS: 200.0, "event_data": '{"b": 2, "a": 1}', "device": "{}"},
        ])
        r_same = fn(existing, incoming, watermark=200.0)
        r_old = fn(existing, df_of([{"id": "k1", TS: 100.0, "event_data": '{"a": 9}', "device": "{}"}]), watermark=200.0)
        res["C07_identical_replay_zero_writes"] = (
            r_same["written_ids"] == 0 and r_same["unchanged_ids_skipped"] == 1
            and r_old["written_ids"] == 0 and r_old["older_ids_skipped"] == 1
            and json.loads(r_old["result"].iloc[0]["event_data"]) == {"a": 1, "b": 2}
        )
    except Exception:
        res["C07_identical_replay_zero_writes"] = False

    # 8. Metadata refresh (same payload, newer timestamp) counts written_ids == 1 & advances watermark
    try:
        existing = df_of([{"id": "k1", TS: 200.0, "event_data": '{"a": 1}', "device": "{}"}])
        incoming = df_of([{"id": "k1", TS: 250.0, "event_data": '{"a": 1}', "device": "{}"}])
        r = fn(existing, incoming, watermark=200.0)
        res["C08_metadata_refresh_counts_written"] = (
            r["written_ids"] == 1 and r["watermark"] == 250.0 and r["result"].iloc[0][TS] == 250.0
        )
    except Exception:
        res["C08_metadata_refresh_counts_written"] = False

    # 9. quarantine_conflicts=True isolates conflicted key (keeps existing), writes good key, conflict doesn't advance watermark
    try:
        existing = df_of([{"id": "k1", TS: 100.0, "event_data": '{"v":0}', "device": "{}"}])
        incoming = df_of([
            {"id": "k1", TS: 300.0, "event_data": '{"v":1}', "device": "{}"},
            {"id": "k1", TS: 300.0, "event_data": '{"v":2}', "device": "{}"},
            {"id": "k2", TS: 200.0, "event_data": '{"v":9}', "device": "{}"},
        ])
        r1 = fn(existing, incoming, watermark=100.0, quarantine_conflicts=True)
        r2 = fn(existing, incoming.iloc[::-1].reset_index(drop=True), watermark=100.0, quarantine_conflicts=True)
        m1 = {row["id"]: row for _, row in r1["result"].iterrows()}
        m2 = {row["id"]: row for _, row in r2["result"].iterrows()}
        res["C09_quarantine_conflicts_keeps_existing"] = (
            set(r1["conflicted_ids"]) == {"k1"}
            and set(r2["conflicted_ids"]) == {"k1"}
            and m1["k1"][TS] == 100.0 and json.loads(m1["k1"]["event_data"]) == {"v": 0}
            and m2["k1"][TS] == 100.0
            and "k2" in m1 and r1["written_ids"] == 1
            and r1["watermark"] == 200.0  # conflicted k1 at 300 must NOT advance watermark!
        )
    except Exception:
        res["C09_quarantine_conflicts_keeps_existing"] = False

    # 10. Default quarantine_conflicts=False raises ValueError on conflict with existing at same timestamp
    try:
        existing = df_of([{"id": "k1", TS: 200.0, "event_data": '{"v":1}', "device": "{}"}])
        incoming = df_of([{"id": "k1", TS: 200.0, "event_data": '{"v":2}', "device": "{}"}])
        raised = False
        try:
            fn(existing, incoming)
        except ValueError:
            raised = True
        res["C10_default_conflict_raises"] = raised
    except Exception:
        res["C10_default_conflict_raises"] = False

    return res


raw_res = check_cs() if mode == "CS" else check_cl()
print(json.dumps({k: bool(v) for k, v in raw_res.items()}))
