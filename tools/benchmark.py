"""Đo đối soát, phiên agent và tổng hợp số liệu review do dev xác nhận."""

import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

if __package__:
    from . import contract, reconcile
else:
    import contract
    import reconcile


CONTEXT = ("case", "snapshot", "cache", "environment")
METRICS = {"elapsed_ms", "heap_bytes", "read_bytes", "writes", "tokens", "retries", "wal_bytes"}


def review_summary(stream):
    """Một dòng cho mỗi PR đã merge trong cùng phạm vi theo dõi do dev xác nhận."""
    rows = csv.DictReader(stream, strict=True)
    missing = {"status": "NOT_RUN", "samples": 0}
    if not rows.fieldnames:
        return missing
    if rows.fieldnames != ["scope", "confirmed", "minutes", "rounds", "first_pass", "escaped"]:
        raise ValueError("Sai cấu trúc CSV review")
    minutes = []
    rounds = accepted = escaped = 0
    scope = None
    for row in rows:
        if None in row:
            raise ValueError("Dư cột review")
        if any(not v or v.strip() in ("", "NOT_RUN") for v in row.values()) or row["confirmed"] == "no":
            return missing
        if row["confirmed"] != "yes" or (scope is not None and row["scope"] != scope):
            raise ValueError("Cần cùng phạm vi và xác nhận của dev")
        scope = row["scope"]
        duration = float(row["minutes"])
        revisions = int(row["rounds"])
        defects = int(row["escaped"])
        if not math.isfinite(duration) or min(duration, revisions, defects) < 0:
            raise ValueError("Chỉ nhận số hữu hạn không âm")
        if row["first_pass"] != ("yes" if revisions == 0 else "no"):
            raise ValueError("Số vòng sửa không khớp với kết quả lần đầu")
        minutes.append(duration)
        rounds += revisions
        accepted += revisions == 0
        escaped += defects > 0
    n = len(minutes)
    if not n:
        return missing
    return dict(status="PASS", samples=n, median_minutes=median(minutes),
                mean_rounds=rounds / n, first_pass_rate=accepted / n, escape_rate=escaped / n)


def session_usage(events):
    """Chỉ lấy bộ đếm tích lũy cuối một phiên Codex với đúng một task hoàn tất."""
    fields = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens", "total_tokens")
    started = complete = False
    usage = None
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "event_msg":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            raise ValueError("Sai cấu trúc sự kiện")
        kind = payload.get("type")
        if kind == "task_started":
            if started:
                raise ValueError("Chỉ đo một task mỗi phiên")
            started = True
        elif kind == "task_complete":
            if not started or complete:
                raise ValueError("Sai thứ tự phiên")
            complete = True
        elif kind == "token_count" and started and not complete:
            info = payload.get("info")
            usage = info.get("total_token_usage") if isinstance(info, dict) else None
    if not complete or not isinstance(usage, dict):
        raise ValueError("Phiên chưa hoàn tất hoặc thiếu số liệu")
    if (any(type(usage.get(k)) is not int or usage[k] < 0 for k in fields)
            or usage["cached_input_tokens"] > usage["input_tokens"]
            or usage["reasoning_output_tokens"] > usage["output_tokens"]
            or usage["input_tokens"] + usage["output_tokens"] != usage["total_tokens"]):
        raise ValueError("Bộ đếm token không nhất quán")
    return {k: usage[k] for k in fields}


def session_metrics(events):
    """Mở rộng session_usage: thêm input chưa cache, số lượt gọi công cụ và thời gian thực thi."""
    items = list(events)
    usage = session_usage(items)
    started_ts = ended_ts = None
    calls = 0
    for event in items:
        if not isinstance(event, dict):
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        et = event.get("type")
        pt = payload.get("type")
        if et == "event_msg" and pt in ("task_started", "task_complete") and isinstance(event.get("timestamp"), str):
            ts = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
            if pt == "task_started":
                started_ts = ts
            else:
                ended_ts = ts
        elif et == "response_item" and pt in ("function_call", "custom_tool_call"):
            calls += 1
    elapsed = round((ended_ts - started_ts).total_seconds(), 3) if started_ts and ended_ts else None
    if elapsed is not None and elapsed < 0:
        raise ValueError("Mốc thời gian phiên không hợp lệ")
    return dict(
        usage,
        uncached_input_tokens=usage["input_tokens"] - usage["cached_input_tokens"],
        tool_calls=calls,
        elapsed_seconds=elapsed,
    )


def summarize(before, after):
    if not before or not after or len(before) != len(after):
        raise ValueError("Cần cùng số lượt đo, khác 0")
    samples = before + after
    if not all(isinstance(s, dict) for s in samples):
        raise ValueError("Mỗi lượt là một object")
    keys = before[0].keys()
    fields = set(CONTEXT) | {"data", "state"}
    metrics = keys - fields
    if not fields <= keys or "elapsed_ms" not in metrics or not metrics <= METRICS:
        raise ValueError("Sai trường benchmark")
    statuses = set()
    for row in samples:
        if row.keys() != keys or any(
            not isinstance(row[k], str) or not row[k].strip() or row[k] != before[0][k] for k in CONTEXT
        ):
            raise ValueError("Khác snapshot, kịch bản, cache, môi trường hoặc metric")
        for k in metrics:
            v = row[k]
            if type(v) not in (float, int) or not math.isfinite(v) or v < 0:
                raise ValueError("Metric phải hữu hạn và không âm")
        for k in ("data", "state"):
            if row[k] not in ("PASS", "FAIL", "NOT_RUN") and not (k == "state" and row[k] == "N/A"):
                raise ValueError("Sai trạng thái")
            if k == "state" and (row[k] == "N/A") != (before[0][k] == "N/A"):
                raise ValueError("Phạm vi state khác nhau")
            statuses.add(row[k])
    result = {k: before[0][k] for k in CONTEXT}
    result["runs"] = len(before)
    result["status"] = next((s for s in ("FAIL", "NOT_RUN") if s in statuses), "PASS")
    for name, group in (("before", before), ("after", after)):
        result[name + "_passed"] = sum(
            s["data"] == "PASS" and s["state"] in ("PASS", "N/A") for s in group
        )
    for metric in sorted(metrics):
        a, b = [sorted(row[metric] for row in group) for group in (before, after)]
        x, y = median(a), median(b)
        rank = math.ceil(0.95 * len(a)) - 1
        result[metric] = dict(
            before=x,
            after=y,
            delta=y - x,
            reduction_pct=round((x - y) / x * 100, 2) if x else None,
            p95_before=a[rank] if len(a) >= 20 else None,
            p95_after=b[rank] if len(b) >= 20 else None,
        )
    return result


def measure(before, after, runs, context, **metrics):
    """Đo hàm chỉ đọc trả trạng thái hoặc dict gồm data, state và metric của lượt."""

    def observe(fn):
        sample = fn()
        if isinstance(sample, str):
            return dict(data=sample, state="N/A")
        if (
            not isinstance(sample, dict)
            or not {"data", "state"} <= sample.keys()
            or sample.keys() & (set(context) | set(metrics) | {"elapsed_ms"})
        ):
            raise ValueError("Kết quả đo thiếu trạng thái hoặc ghi đè điều kiện")
        return sample

    def passed(sample):
        return sample["data"] == "PASS" and sample["state"] in ("PASS", "N/A")

    if set(context) != set(CONTEXT) or context["cache"] != "warm":
        raise ValueError("Đo lặp chỉ dùng cache warm")
    if not 1 <= runs <= 1000:
        raise ValueError("Số lượt phải nằm trong 1..1000")
    groups = {"before": [], "after": []}
    pair = [("before", before), ("after", after)]
    for _, fn in pair:
        if not passed(observe(fn)):
            raise ValueError("Đầu vào chuẩn phải qua cả hai phép kiểm trước khi đo")
    for i in range(runs):
        for name, fn in pair if i % 2 == 0 else reversed(pair):
            start = perf_counter_ns()
            observation = observe(fn)
            elapsed = (perf_counter_ns() - start) / 1e6
            groups[name].append(dict(context, **metrics, elapsed_ms=elapsed, **observation))
    report = summarize(**groups)
    # Tách lượt đo heap vì tracemalloc làm thay đổi thời gian thực thi.
    for name, fn in pair:
        if tracemalloc.is_tracing():
            raise ValueError("Hãy tắt profiler ngoài trước khi đo heap")
        tracemalloc.start()
        try:
            if not passed(observe(fn)):
                raise ValueError("Kết quả thay đổi khi đo bộ nhớ")
            report[name + "_peak_python_bytes"] = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    return dict(summary=report, samples=groups)


def csv_trial(spec, left, right, value, runs):
    if value in spec["key"] or spec["columns"].get(value) != "integer" or spec.get("replay"):
        raise ValueError("Chọn cột số nguyên ngoài khóa, hợp đồng CSV không yêu cầu state")

    def baseline():
        a = reconcile.read_rows(left, spec["key"], value)
        b = reconcile.read_rows(right, spec["key"], value)
        return "PASS" if a == b else "FAIL"

    def candidate():
        return contract.compare(spec, left, right)["status"]

    def snapshot():
        return ":".join(hashlib.sha256(p.read_bytes()).hexdigest() for p in (left, right))

    context = dict(case=spec["dataset"], snapshot=snapshot(), cache="warm", environment=sys.platform)
    result = measure(
        baseline, candidate, runs, context, read_bytes=left.stat().st_size + right.stat().st_size
    )
    if snapshot() != context["snapshot"]:
        raise ValueError("Đầu vào thay đổi khi đo")
    result["summary"]["contract_sha256"] = hashlib.sha256(
        json.dumps(spec, sort_keys=True).encode()
    ).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_subparsers(dest="action", required=True)
    trial = mode.add_parser("csv")
    for arg in ("contract", "expected", "actual"):
        trial.add_argument(arg, type=Path)
    trial.add_argument("--value", required=True)
    trial.add_argument("--runs", type=int, default=30)
    mode.add_parser("report").add_argument("samples", type=Path)
    mode.add_parser("review-summary").add_argument("reviews", type=Path)
    usage_cmd = mode.add_parser("usage")
    usage_cmd.add_argument("session", type=Path)
    usage_cmd.add_argument("--metrics", action="store_true",
                           help="Báo thêm uncached_input_tokens, tool_calls và elapsed_seconds")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "review-summary":
            with args.reviews.open(encoding="utf-8-sig", newline="") as stream:
                result = review_summary(stream)
            print(json.dumps(result))
            return 0 if result["status"] == "PASS" else 2
        if args.action == "usage":
            with args.session.open(encoding="utf-8-sig") as stream:
                loader = session_metrics if args.metrics else session_usage
                print(json.dumps(loader(json.loads(line) for line in stream if line.strip())))
            return 0
        if args.action == "csv":
            spec = contract.load(args.contract)
            contract.validate(spec)
            result = csv_trial(spec, args.expected, args.actual, args.value, args.runs)
        else:
            samples = contract.load(args.samples)
            if (
                not isinstance(samples, dict)
                or samples.keys() != {"before", "after"}
                or not all(isinstance(v, list) for v in samples.values())
            ):
                raise ValueError("Cần hai danh sách before và after")
            result = dict(summary=summarize(samples["before"], samples["after"]), samples=samples)
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        parser.error(str(exc))
    s = result["summary"]
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(s["status"], "·", s["case"], "·", s["runs"], "lượt mỗi bản ·", s["cache"])
        print("Lượt đạt (gốc → mới)", s["before_passed"], "→", s["after_passed"])
        print("| Metric | Gốc | Mới | Giảm % | p95 gốc | p95 mới |")
        print("|---|---:|---:|---:|---:|---:|")
        for field in sorted(METRICS.intersection(s)):
            cells = [
                s[field][k] for k in ("before", "after", "reduction_pct", "p95_before", "p95_after")
            ]
            print("|", field, "|", " | ".join("—" if v is None else f"{v:.4f}" for v in cells), "|")
        if "before_peak_python_bytes" in s:
            print(
                "Đỉnh heap Python (byte, 1 lượt riêng)",
                s["before_peak_python_bytes"],
                "→",
                s["after_peak_python_bytes"],
            )
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2}[s["status"]]


if __name__ == "__main__":
    sys.exit(main())
