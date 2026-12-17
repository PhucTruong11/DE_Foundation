"""Đo hai bản route.py cục bộ tin cậy. Chỉ dùng dữ liệu giả lập trong CSV cạnh tệp này."""

import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

import tiktoken


CASES = (Path(__file__).with_suffix(".csv"), Path(__file__).with_name("route_transfer.csv"))


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(path):
    spec = importlib.util.spec_from_file_location("router", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.route


def score(row, result, encode):
    prompt = result["prompt"]
    skill = result["skill"].split("/")[1].removeprefix("de-")
    return {
        "id": row["id"], "skill": skill, "mode": result["mode"],
        "workflow": ">".join(result.get("workflow", [])) or None,
        "domains": result.get("domains", []),
        "read_only": result.get("read_only"),
        "edit_cue": any(w in prompt for w in ("Gộp patch", "Viết test để", "An toàn thì sửa",
                                               "sửa gọn tại gốc", "sửa tối thiểu tại gốc", "Kiểm test đích và diff")),
        "prompt_tokens": len(encode(prompt)),
        "json_tokens": len(encode(json.dumps(result, ensure_ascii=False))),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = []
    for file in CASES:
        with file.open(encoding="utf8", newline="") as stream:
            cases.extend(csv.DictReader(stream))
    if len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Duplicate ID")
    enc = tiktoken.get_encoding("o200k_base")
    paths = {"A": args.before, "B": args.after}
    routers = {k: load(path) for k, path in paths.items()}
    data = {"cases_sha256": {f.name: sha(f) for f in CASES}, "script_sha256": sha(Path(__file__)),
            "python": platform.python_version(), "tiktoken": tiktoken.__version__, "encoding": enc.name}
    for arm, route in routers.items():
        rows = [score(c, route(c["task"]), enc.encode) for c in cases]
        data[arm] = dict(sha256=sha(paths[arm]), rows=rows, us_per_task=[], cli_ms=[])
    rng = random.Random(1712)
    tasks = [c["task"] for c in cases]
    for i in range(32):
        rng.shuffle(tasks)
        for arm in ("AB" if i % 2 == 0 else "BA"):
            route = routers[arm]
            start = perf_counter_ns()
            for task in tasks:
                route(task)
            elapsed = perf_counter_ns() - start
            if i >= 2:
                data[arm]["us_per_task"].append(round(elapsed / len(tasks) / 1000, 3))
    # Tách chi phí tạo tiến trình và in JSON khỏi thời gian gọi hàm trong bộ nhớ.
    for i, case in enumerate(cases[-24:]):
        for arm in ("AB" if i % 2 == 0 else "BA"):
            start = perf_counter_ns()
            raw = subprocess.check_output([sys.executable, "-B", "-X", "utf8", str(paths[arm]), case["task"], "--json"])
            duration = (perf_counter_ns() - start) / 1e6
            if json.loads(raw) != routers[arm](case["task"]):
                raise ValueError("CLI differs from API")
            data[arm]["cli_ms"].append(round(duration, 3))
    for arm in routers:
        rows = data[arm]["rows"]
        print(arm, "median us", median(data[arm]["us_per_task"]), "cli ms", median(data[arm]["cli_ms"]))
        for group in ["P", "C", "R", "M", "F", "T", ""]:
            pairs = [(c, r) for c, r in zip(cases, rows) if c["id"].startswith(group)]
            correct = {k: sum(c[k] == r[k] for c, r in pairs) if any(r[k] for c, r in pairs) else None
                       for k in ("skill", "mode", "workflow")}
            correct["both"] = sum(c["skill"] == r["skill"] and c["mode"] == r["mode"] for c, r in pairs)
            correct["domain"] = sum(c["domain"] in r["domains"] for c, r in pairs if c["domain"])
            correct["edit_leak"] = sum(r["edit_cue"] for c, r in pairs if "code" not in c["workflow"])
            print(group or "all", len(pairs), correct,
                  "prompt", sum(r["prompt_tokens"] for c, r in pairs),
                  "json", sum(r["json_tokens"] for c, r in pairs))
        for c, r in zip(cases, rows):
            for k in ("skill", "mode", "workflow"):
                if r[k] and r[k] != c[k]:
                    print(c["id"], k, r[k], "expected", c[k])
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
