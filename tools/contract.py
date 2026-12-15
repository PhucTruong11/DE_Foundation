"""Đối soát hai trích xuất CSV nhỏ với hợp đồng JSON và bằng chứng replay."""

import argparse
from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
from functools import lru_cache
import json
from pathlib import Path
import re
import sys


def check_grain(expected_keys, actual_keys):
    """So số lần xuất hiện mỗi khóa với danh sách kỳ vọng độc lập trên fixture."""
    expected, actual = Counter(expected_keys), Counter(actual_keys)
    if not expected and not actual:
        raise ValueError("Hai mẫu rỗng không chứng minh grain")
    if expected != actual:
        missing = sum((expected - actual).values())
        extra = sum((actual - expected).values())
        raise ValueError(f"Thiếu {missing} dòng, thừa {extra} dòng theo khóa")


def active_keys(history, *, known, at):
    """Kiểm lịch sử đã chọn phiên bản, rồi trả khóa hiệu lực tại at theo [start, end)."""
    ends = {}
    active = set()
    for key, start, end, observed in sorted(history, key=lambda row: row[1]):
        if observed > known:
            raise ValueError("Lịch sử chứa phiên bản chưa biết tại mốc chốt")
        if end is not None and end <= start:
            raise ValueError("Khoảng hiệu lực rỗng hoặc đảo chiều")
        if key in ends and (ends[key] is None or start < ends[key]):
            raise ValueError("Các phiên bản cùng khóa chồng lấn")
        ends[key] = end
        if start <= at and (end is None or at < end):
            active.add(key)
    return active


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Trùng trường JSON")
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(Z|\+00:00)", value
    ):
        raise ValueError("Cần timestamp UTC")
    stamp = value.replace("Z", "+00:00")
    if "." in stamp:
        # Python 3.10 chỉ nhận 3 hoặc 6 chữ số thập phân.
        stamp = stamp[:-6].ljust(26, "0") + "+00:00"
    try:
        return datetime.fromisoformat(stamp)
    except ValueError:
        raise ValueError("Ngày giờ UTC không hợp lệ") from None


def integer(value):
    if not re.fullmatch(r"-?[0-9]+", value):
        raise ValueError
    return int(value)


def converter(kind):
    if kind == "utc":
        return lru_cache(maxsize=256)(utc)
    simple = {"text": str, "integer": integer}
    if isinstance(kind, str) and kind in simple:
        return simple[kind]
    match = re.fullmatch(r"decimal\(([0-9]{1,2}),([0-9]{1,2})\)", str(kind))
    if not match:
        raise ValueError("Kiểu cột không hợp lệ")
    precision, scale = map(int, match.groups())
    if not 0 <= scale <= precision or precision == 0:
        raise ValueError("Sai precision/scale")

    pattern = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")

    def decimal(value):
        if not pattern.fullmatch(value):
            raise ValueError
        whole, _, fraction = value.lstrip("-").partition(".")
        if len(whole.lstrip("0")) > precision - scale or len(fraction) > scale:
            raise ValueError
        return Decimal(value)

    return decimal


def validate(spec):
    required = {"dataset", "columns", "key"}
    if (
        not isinstance(spec, dict)
        or not required <= spec.keys()
        or spec.keys() - required - {"nullable", "constants", "replay"}
    ):
        raise ValueError("Sai trường hợp đồng")
    cols = spec["columns"]
    key, nullable = spec["key"], spec.get("nullable", [])
    fixed = spec.get("constants", {})
    if (
        not isinstance(spec["dataset"], str)
        or not spec["dataset"].strip()
        or not isinstance(cols, dict)
        or not cols
        or not all(c.strip() for c in cols)
        or not isinstance(spec.get("replay", False), bool)
        or not key
    ):
        raise ValueError("Thiếu dataset, schema hoặc khóa hợp lệ")
    for names in (key, nullable):
        if (
            not isinstance(names, list)
            or not all(isinstance(c, str) and c in cols for c in names)
            or len(set(names)) != len(names)
        ):
            raise ValueError("Sai danh sách cột")
    if (
        not isinstance(fixed, dict)
        or not fixed.keys() <= cols.keys()
        or not all(isinstance(v, str) and v.strip() for v in fixed.values())
        or set(nullable).intersection(key + list(fixed))
    ):
        raise ValueError("Sai ràng buộc NULL hoặc hằng số")
    return {name: converter(kind) for name, kind in cols.items()}


def read(path, spec, parsers, side):
    fixed = spec.get("constants", {})
    nullable = set(spec.get("nullable", []))
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if len(header) != len(parsers) or set(header) != parsers.keys():
            raise ValueError(f"{side} · schema khác hợp đồng")
        layout = [(header.index(col), col, parser) for col, parser in parsers.items()]
        indices = [list(parsers).index(k) for k in spec["key"]]
        for raw in reader:
            if len(raw) != len(header):
                raise ValueError(f"{side} · dòng {reader.line_num} sai số cột")
            values = []
            for i, name, parse in layout:
                value = raw[i]
                if not value and name in nullable:
                    values.append(None)
                    continue
                try:
                    if not value.strip() or (name in fixed and fixed[name] != value):
                        raise ValueError
                    values.append(parse(value))
                except ValueError:
                    raise ValueError(f"{side} · dòng {reader.line_num} sai cột {name}") from None
            key = tuple(values[i] for i in indices)
            yield key, tuple(values)


def recovery(evidence):
    """Đối chiếu ảnh chụp đã chuẩn hóa của một phép thử lỗi, retry và replay không ghi."""
    phases = ("before", "expected", "failed", "retried", "replayed")
    missing = dict(status="NOT_RUN", failed=[])
    if not isinstance(evidence, dict) or evidence.get("fault_seen") is not True:
        return missing
    writes = evidence.get("replay_writes")
    if type(writes) is not int or writes < 0:
        return missing
    for phase in phases:
        snap = evidence.get(phase)
        if (not isinstance(snap, dict) or snap.keys() != {"data", "state"}
                or not all(isinstance(v, str) and v.strip() for v in snap.values())):
            return missing
    failed = []
    for phase in ("failed", "retried", "replayed"):
        target = "before" if phase == "failed" else "expected"
        if evidence[phase] != evidence[target]:
            failed.append(phase)
    if writes:
        failed.append("replay_writes")
    return dict(status="FAIL" if failed else "PASS", failed=failed)


def replay_ok(state):
    counts = {"actual_writes", "reported_writes", "unchanged_writes"}
    if (
        not isinstance(state, dict)
        or state.keys() != counts | {"before", "after", "expected"}
        or any(type(state[k]) is not int or state[k] < 0 for k in counts)
    ):
        raise ValueError("Sai bằng chứng số ghi")

    def marks(name):
        values = state[name]
        if not isinstance(values, dict) or not values or not all(k.strip() for k in values):
            raise ValueError("Thiếu watermark theo khóa")
        return {key: utc(value) for key, value in values.items()}

    before, after, expected = map(marks, ("before", "after", "expected"))
    return (
        before.keys() == after.keys()
        and after == expected
        and all(after[k] >= v for k, v in before.items())
        and state["actual_writes"] == state["reported_writes"]
        and state["unchanged_writes"] == 0
    )


def compare(spec, expected, actual, state=None):
    parsers = validate(spec)
    if expected.samefile(actual):
        raise ValueError("Cần hai file khác nhau")
    remaining = {}
    for key, row in read(expected, spec, parsers, "expected"):
        if key in remaining:
            raise ValueError("expected · khóa trùng")
        remaining[key] = row
    count = len(remaining)
    seen = set()
    extra = changed = 0
    for key, row in read(actual, spec, parsers, "actual"):
        if key in seen:
            raise ValueError("actual · khóa trùng")
        seen.add(key)
        original = remaining.pop(key, None)
        if original is None:
            extra += 1
        elif original != row:
            changed += 1
    if not count or not seen:
        raise ValueError("Thiếu dữ liệu")
    missing = len(remaining)
    replay = "NOT_RUN" if state is None else ("PASS" if replay_ok(state) else "FAIL")
    status = "FAIL" if missing or extra or changed or replay == "FAIL" else "PASS"
    if spec.get("replay") and replay == "NOT_RUN" and status == "PASS":
        status = "NOT_RUN"
    return dict(
        dataset=spec["dataset"],
        status=status,
        expected=count,
        actual=len(seen),
        missing=missing,
        extra=extra,
        changed=changed,
        replay=replay,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("contract", "expected", "actual"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--state", type=Path)
    args = parser.parse_args()
    try:
        result = compare(
            load(args.contract), args.expected, args.actual, load(args.state) if args.state else None
        )
    except (OSError, UnicodeError, csv.Error, json.JSONDecodeError):
        print("ERROR: kiểm tra file, UTF-8, JSON hoặc CSV", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
