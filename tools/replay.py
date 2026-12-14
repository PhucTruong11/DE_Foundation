"""Hai hợp đồng replay mẫu trong bộ nhớ. Chạy self-test hoặc dùng qua adapter Python."""

import argparse
from decimal import Decimal
import json
import sys
import unittest
from copy import deepcopy

if __package__:
    from . import mutation
else:
    import mutation

RISKS = ("key", "window", "value", "conflict", "stale", "metadata", "regress", "count", "mutate")


def implementation(profile, fault=None):
    """Tạo bản chuẩn hoặc chỉ bật một lỗi. Fixture đã chuẩn hóa, không kết nối DB."""
    if profile not in ("candle", "event") or fault not in (None, *RISKS):
        raise ValueError("Sai profile hoặc mã lỗi")
    candle = profile == "candle"

    def value(row):
        if candle:
            return (float if fault == "value" else Decimal)(row["close"])
        return str(row["payload"]) if fault == "value" else row["payload"]

    def merge(current, rows, watermark, *bounds):
        buckets = {}
        for row in rows:
            if candle:
                ts = row["bar_ts"]
                if fault != "window" and (ts % 3600 or ts + 3600 > bounds[0]):
                    continue
                key = row["symbol"] if fault == "key" else (row["symbol"], ts)
            else:
                key = row["id"]
                if fault != "key" and (not isinstance(key, str) or not key.strip()):
                    raise ValueError("Thiếu ID")
                if fault != "window" and not bounds[0] <= row["received"] < bounds[1]:
                    continue
            buckets.setdefault(key, []).append(row)

        out = current if fault == "mutate" else current.copy()
        writes, rejected = 0, set()
        for key, versions in buckets.items():
            head = max(versions, key=lambda r: r["received"])
            t = head["received"]
            prior = current.get(key)
            conflicts = any(value(r) != value(head) for r in versions if candle or r["received"] == t)
            if prior and prior["received"] == t and value(head) != value(prior):
                conflicts = True
            if conflicts and fault != "conflict":
                rejected.add(key)
                continue
            if prior:
                if t == prior["received"] or (t < prior["received"] and fault != "stale"):
                    continue
                if fault == "metadata" and value(head) == value(prior):
                    continue
            out[key] = head
            writes += 1
            stamp = head["bar_ts"] if candle else t
            watermark = stamp if watermark is None or fault == "regress" else max(watermark, stamp)
        return out, watermark, len(rows) if fault == "count" else writes, rejected

    if candle:

        def candles(current, rows, watermark, cutoff):
            return merge(current, rows, watermark, cutoff)

        return candles

    def events(current, rows, watermark, start, end):
        return merge(current, rows, watermark, start, end)

    return events


def regression_suite(profile, fn):
    """Đáp án tính riêng cho từng ca, không gọi reference để sinh expected."""
    candle = profile == "candle"
    bounds = (7200,) if candle else (10, 100)
    key = ("X", 0) if candle else "X"
    base = (
        dict(symbol="X", bar_ts=0, close="1", received=60)
        if candle
        else dict(id="X", payload={"a": 1, "b": {"c": 2}}, received=60)
    )
    changed = dict(base, close="2") if candle else dict(base, payload={"a": 3})

    class Replay(unittest.TestCase):
        def test_stale_only(self):
            current = {key: base}
            saved = deepcopy(current)
            self.assertEqual(
                fn(current, [dict(changed, received=20)], 80, *bounds), (saved, 80, 0, set())
            )
            self.assertEqual(current, saved)

        def test_equal_version_different_value(self):
            saved = {key: deepcopy(base)}
            self.assertEqual(fn({key: base}, [changed], 80, *bounds), (saved, 80, 0, {key}))

        def test_replay(self):
            stamp = 0 if candle else 60
            first = fn({}, [base, base], None, *bounds)
            self.assertEqual(first, ({key: base}, stamp, 1, set()))
            self.assertEqual(
                fn(first[0], [deepcopy(base)], stamp, *bounds), ({key: base}, stamp, 0, set())
            )

        def test_metadata_and_backfill(self):
            newer = dict(base, received=90)
            current = {key: base}
            saved = deepcopy(current)
            self.assertEqual(fn(current, [newer, newer], 8000, *bounds), ({key: newer}, 8000, 1, set()))
            self.assertEqual(current, saved)

        def test_conflict(self):
            other = dict(base, symbol="Y") if candle else dict(base, id="Y")
            good = {("Y", 0) if candle else "Y": other}
            for batch in ([base, base, changed, other], [other, changed, base, base]):
                self.assertEqual(fn({}, batch, None, *bounds), (good, 0 if candle else 60, 1, {key}))

        def test_older_conflict(self):
            fresh = dict(base, received=90)
            expected = ({}, None, 0, {key}) if candle else ({key: fresh}, 90, 1, set())
            self.assertEqual(fn({}, [base, changed, fresh], None, *bounds), expected)

        def test_value(self):
            if candle:
                other = dict(base, close="1.000000000000000001")
                self.assertEqual(fn({}, [base, other], None, *bounds), ({}, None, 0, {key}))
            else:
                other = dict(base, payload={"b": {"c": 2}, "a": 1})
                self.assertEqual(fn({key: base}, [other], 60, *bounds), ({key: base}, 60, 0, set()))

        def test_window(self):
            outside = dict(base, bar_ts=7200) if candle else dict(base, received=100)
            self.assertEqual(fn({}, [outside], None, *bounds), ({}, None, 0, set()))

        def test_key(self):
            if candle:
                later = dict(base, bar_ts=3600)
                self.assertEqual(
                    fn({}, [base, later], None, *bounds),
                    ({key: base, ("X", 3600): later}, 3600, 2, set()),
                )
            else:
                with self.assertRaises(ValueError):
                    fn({}, [base, dict(base, id=" ")], None, *bounds)

    return unittest.defaultTestLoader.loadTestsFromTestCase(Replay)


def check(profile, suite_for=None, findings=None, *, candidate=None):
    if suite_for is None:

        def suite_for(fn):
            return regression_suite(profile, fn)

    return mutation.audit(
        suite_for,
        implementation(profile),
        {k: implementation(profile, k) for k in RISKS},
        findings,
        candidate=candidate,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("candle", "event"))
    result = check(parser.parse_args().profile)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit({"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[result["status"]])
