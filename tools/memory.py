"""Tra cứu vòng đời bài học trong kho chung. Không tự thu thập log dự án."""

import argparse
import json
from pathlib import Path
import re
import sys

INDEX = Path(__file__).resolve().parents[1] / "library/lessons.json"
STATUSES = ("proposed", "verified", "deprecated")
FIELDS = {
    "status",
    "risk",
    "counterexample",
    "id",
    "project",
    "revision",
    "tags",
    "problem",
    "action",
    "applies",
    "exclude",
    "test",
    "benchmark",
    "evidence",
}


def lessons(path=INDEX):
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError("Thiếu bài học")
    seen = set()
    for row in records:
        if (
            not isinstance(row, dict)
            or row.keys() != FIELDS
            or not all(isinstance(row[k], str) and row[k].strip() for k in FIELDS - {"tags"})
            or not isinstance(row["tags"], list)
            or not row["tags"]
            or not all(isinstance(t, str) and t.strip() for t in row["tags"])
            or row["status"] not in STATUSES
            or not re.fullmatch("[a-z][a-z0-9_]{0,63}", row["risk"])
            or row["id"] in seen
            or not re.fullmatch("[0-9a-f]{7,40}", row["revision"])
        ):
            raise ValueError("Bài học thiếu trường, trùng id hoặc sai phiên bản")
        for field in ("test", "evidence"):
            name, *selectors = row[field].split("::")
            if any(not re.fullmatch(r"[\w.-]+", part) for part in selectors):
                raise ValueError("Định danh test không hợp lệ")
            if not re.fullmatch(r"[\w./-]+", name) or set(name.split("/")) & {"", ".", ".."}:
                raise ValueError("Chỉ lưu tham chiếu tương đối trong repo")
        seen.add(row["id"])
    return records


def find(records, query="", project="", *, risk="", status="verified"):
    for row in records:
        if status is not None and row["status"] != status:
            continue
        if risk and row["risk"] != risk:
            continue
        if project and project.casefold() != row["project"].casefold():
            continue
        text = " ".join(" ".join(v) if isinstance(v, list) else v for v in row.values()).casefold()
        if all(term in text for term in query.casefold().split()):
            yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--project", default="")
    parser.add_argument("--risk", default="")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", choices=STATUSES, default="verified")
    group.add_argument("--all", action="store_true")
    args = parser.parse_args()
    try:
        result = list(find(lessons(), args.query, args.project, risk=args.risk,
                           status=None if args.all else args.status))
    except (OSError, ValueError):
        parser.error("Kiểm tra lại library/lessons.json")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result else 1)
