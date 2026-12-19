"""Kiểm tra lịch làm việc từ một bảng tasks.md. Không nhận việc hay ghi dữ liệu."""
import argparse
import itertools
import json
from pathlib import Path
import re


ROW = re.compile(
    r"- \[([ xX])\] (T\d{3,}) (\[P\] )?([^|]+)\| owner=([\w.-]+) "
    r"\| ac=([\w.-]+(?:,[\w.-]+)*) \| writes=(\S+)"
)


def scope(value):
    # Bảo thủ với đường dẫn Windows, coi mọi thư mục là phạm vi bao trùm.
    parts = value.replace("\\", "/").casefold().split("/")
    if any(not re.fullmatch(r"@?[\w.-]+", p) or p.endswith(".") for p in parts):
        raise ValueError(f"Phạm vi ghi không hợp lệ: {value}")
    return parts


def check(text):
    batches = []
    ids = set()
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not (re.match(r"(?:[-*+]|\d+[.)])\s*(?:\[|T\d)", line)
                or "| owner=" in line):
            continue
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"Dòng {number}: cần task theo mẫu owner, ac, writes")
        mark, key, parallel, description, owner, ac, writes = match.groups()
        if key in ids or not description.strip() or not re.search(r"\w", owner):
            raise ValueError(f"Dòng {number}: task trùng hoặc thiếu thông tin {key}")
        if any(not re.search(r"\w", value) for value in ac.split(",")):
            raise ValueError(f"Dòng {number}: thiếu mã AC")
        ids.add(key)
        paths = [] if writes == "-" else writes.split(",")
        for path in paths:
            scope(path)
        if not parallel or not batches or not batches[-1][0]["parallel"]:
            batches.append([])
        batches[-1].append(dict(id=key, done=mark != " ", parallel=bool(parallel),
                                owner=owner, ac=ac.split(","), writes=paths))
    if not batches:
        raise ValueError("Thiếu danh sách task")

    ready = []
    for batch in batches:
        if ready and any(t["done"] for t in batch):
            raise ValueError(f"{batch[0]['id']}: đã đánh dấu xong khi nhóm trước còn mở")
        for a, b in itertools.combinations(batch, 2):
            pair = f"{a['id']} / {b['id']}"
            if a["owner"].casefold() == b["owner"].casefold():
                raise ValueError(f"{pair}: trùng owner trong nhóm [P]")
            for x, y in itertools.product(map(scope, a["writes"]), map(scope, b["writes"])):
                size = min(len(x), len(y))
                if x[:size] == y[:size]:
                    raise ValueError(f"{pair}: cùng ghi {'/'.join(x[:size])}")
        if not ready:
            ready = [t["id"] for t in batch if not t["done"]]
    return {"ready": ready, "batches": batches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path)
    args = parser.parse_args()
    try:
        result = check(args.tasks.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
