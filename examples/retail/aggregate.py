"""Demonstrate the fixed retail exercise on a complete, synthetic snapshot."""

import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys


LOCAL = timezone(timedelta(hours=7))
DAY = "2026-12-01"
CUTOFF = datetime(2026, 12, 2, 7, tzinfo=LOCAL)
SIGNS = {"payment": 1, "refund": -1}


def timestamp(text):
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timezone required")
    return parsed.astimezone(LOCAL)


def aggregate(events):
    seen = {}
    totals = {}
    for event in events:
        if timestamp(event["ingested_at"]) >= CUTOFF:
            continue
        event_id = event["event_id"]
        channel = event["sales_channel"]
        amount = int(event["amount_vnd"])
        if not event_id.strip() or not channel.strip() or amount <= 0:
            raise ValueError("invalid event")
        payload = {k: v for k, v in event.items() if k != "ingested_at"}
        if event_id in seen:
            if seen[event_id] != payload:
                raise ValueError("conflicting event versions")
            continue
        seen[event_id] = payload
        if timestamp(event["event_at"]).date().isoformat() == DAY:
            totals[channel] = totals.get(channel, 0) + SIGNS[event["kind"]] * amount
    return [(DAY, channel, net) for channel, net in sorted(totals.items())]


if __name__ == "__main__":
    with Path(__file__).with_name("events.csv").open(encoding="utf-8", newline="") as stream:
        rows = aggregate(csv.DictReader(stream))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["day", "channel", "net_vnd"])
    writer.writerows(rows)
