"""Đối chiếu cục bộ ID và trạng thái của một dbt build toàn bộ model và data test."""

import argparse
import json
from pathlib import Path
import sys


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON key")
    return obj


def _inventory(manifest):
    expected = {}
    for key, node in manifest["nodes"].items():
        kind = node["resource_type"]
        if node["unique_id"] != key or not key.startswith(kind + "."):
            raise ValueError("invalid node identity")
        if kind == "model" and node["config"]["materialized"] in {"view", "table", "incremental"}:
            expected[key] = "success"
        elif kind == "test":
            expected[key] = "pass"
        else:
            raise ValueError("unsupported node")
    if set(expected.values()) != {"success", "pass"} or manifest.get("unit_tests"):
        raise ValueError("expected models and data tests only")
    return expected


def check(manifest, output, *, allow_noop=(), invocation_id=None):
    """Chỉ kiểm artifact. Không dùng kết quả này làm quyền công bố."""
    try:
        left, right = manifest["metadata"], output["metadata"]
        base = "https://schemas.getdbt.com/dbt/"
        if (left["dbt_schema_version"] != base + "manifest/v12.json"
                or right["dbt_schema_version"] != base + "run-results/v6.json"
                or output["args"]["which"] != "build"):
            return {"status": "NOT_RUN", "reason": "unsupported_format_or_command"}
        for meta in (left, right):
            for field in ("invocation_id", "dbt_version"):
                if not isinstance(meta[field], str) or not meta[field].strip():
                    raise ValueError("invalid metadata")
        if (left["invocation_id"] != right["invocation_id"]
                or left["dbt_version"] != right["dbt_version"]
                or (invocation_id is not None and left["invocation_id"] != invocation_id)):
            return {"status": "FAIL", "reason": "invocation_or_version_mismatch"}

        expected = _inventory(manifest)
        optional = {}
        for key in allow_noop:
            node = manifest.get("exposures", {}).get(key)
            if (not key.startswith("exposure.") or not node
                    or node["resource_type"] != "exposure" or node["unique_id"] != key):
                return {"status": "FAIL", "reason": "undeclared_exposure"}
            optional[key] = "no-op"

        rows = output["results"]
        if not isinstance(rows, list):
            raise ValueError("invalid results")
        actual = {r["unique_id"]: r["status"] for r in rows}
        allowed = expected | optional
        errors = {
            "duplicate": len(rows) - len(actual),
            "missing": len(expected.keys() - actual.keys()),
            "unexpected": len(actual.keys() - allowed.keys()),
            "wrong_status": sum(actual[k] != allowed[k] for k in allowed.keys() & actual.keys()),
        }
        return {
            "status": "FAIL" if any(errors.values()) else "PASS",
            "models": sum(s == "success" for s in expected.values()),
            "tests": sum(s == "pass" for s in expected.values()),
            "no_op": sum(actual.get(k) == "no-op" for k in optional),
            "invocation_pinned": invocation_id is not None,
            **errors,
        }
    except (KeyError, TypeError, AttributeError, ValueError):
        return {"status": "NOT_RUN", "reason": "invalid_or_unsupported_inventory"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Thư mục artifact của cùng một dbt build")
    parser.add_argument("--allow-noop", action="append", default=[], help="ID exposure được phép, có thể lặp")
    parser.add_argument("--invocation-id", help="ID dbt dự kiến từ bằng chứng độc lập")
    args = parser.parse_args()
    try:
        manifest, results = (
            json.loads((args.target / name).read_bytes(), object_pairs_hook=_object)
            for name in ("manifest.json", "run_results.json")
        )
        report = check(manifest, results, allow_noop=args.allow_noop, invocation_id=args.invocation_id)
    except (OSError, ValueError, RecursionError):
        report = {"status": "NOT_RUN", "reason": "unreadable_or_invalid_json"}
    print(json.dumps(report))
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
