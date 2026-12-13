"""Compare small, independently prepared CSV extracts at a declared grain."""

import argparse
import csv
from pathlib import Path
import re
import sys


def read_rows(path, keys, value):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not fields or len(set(fields)) != len(fields) or any(not f.strip() for f in fields):
            raise ValueError("missing, blank or duplicate header")
        if not set([*keys, value]).issubset(fields):
            raise ValueError("required column missing")
        for row in reader:
            line = reader.line_num
            if None in row or None in row.values():
                raise ValueError(f"line {line}: inconsistent column count")
            key = tuple(row[k] for k in keys)
            if any(not part.strip() for part in key):
                raise ValueError(f"line {line}: empty key")
            if key in rows:
                raise ValueError(f"line {line}: duplicate key")
            if not re.fullmatch(r"-?[0-9]+", row[value]):
                raise ValueError(f"line {line}: expected integer units")
            rows[key] = int(row[value])
    if not rows:
        raise ValueError("empty extract requires separate completeness evidence")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path)
    parser.add_argument("actual", type=Path)
    parser.add_argument("--key", nargs="+", required=True)
    parser.add_argument("--value", required=True)
    args = parser.parse_args(argv)
    if len(set(args.key)) != len(args.key) or args.value in args.key:
        parser.error("key columns must be unique and distinct from the value column")
    side = "expected"
    try:
        if args.expected.samefile(args.actual):
            parser.error("expected and actual must be different files")
        expected = read_rows(args.expected, args.key, args.value)
        side = "actual"
        actual = read_rows(args.actual, args.key, args.value)
    except (OSError, UnicodeError, csv.Error):
        print("ERROR: check file paths, UTF-8 encoding and CSV format", file=sys.stderr)
        return 2
    except ValueError as error:
        print(f"ERROR: {side}: {error}", file=sys.stderr)
        return 2

    missing = len(expected.keys() - actual.keys())
    extra = len(actual.keys() - expected.keys())
    changed = sum(expected[k] != actual[k] for k in expected.keys() & actual.keys())
    print(f"expected rows={len(expected)} total={sum(expected.values())}")
    print(f"actual   rows={len(actual)} total={sum(actual.values())}")
    print(f"missing={missing} extra={extra} changed={changed}")
    if missing or extra or changed:
        print("FAIL")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
