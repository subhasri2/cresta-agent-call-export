#!/usr/bin/env python3
"""Insert sample conversations for local demo and interview walkthrough."""

from __future__ import annotations

import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone

import clickhouse_connect

AGENT_IDS = [
    uuid.UUID("11111111-1111-1111-1111-111111111111"),
    uuid.UUID("22222222-2222-2222-2222-222222222222"),
    uuid.UUID("33333333-3333-3333-3333-333333333333"),
]

STATUSES = ["Answered", "Missed", "Rejected", "Hangup", "Voicemail"]


def get_client():
    return clickhouse_connect.get_client(
        host=os.environ.get("CLICKHOUSE_HOST", "localhost"),
        port=int(os.environ.get("CLICKHOUSE_PORT", "8123")),
        username=os.environ.get("CLICKHOUSE_USER", "default"),
        password=os.environ.get("CLICKHOUSE_PASSWORD", ""),
        database=os.environ.get("CLICKHOUSE_DATABASE", "default"),
    )


def build_rows(report_date: datetime.date, calls_per_agent: int = 20) -> list[tuple]:
    rows = []
    day_start = datetime.combine(report_date, datetime.min.time(), tzinfo=timezone.utc)

    for agent_id in AGENT_IDS:
        for _ in range(calls_per_agent):
            offset_minutes = random.randint(0, 23 * 60 + 59)
            duration = random.choice([0, 30, 60, 120, 180, 300, 420, 600, 900])
            call_start = day_start + timedelta(minutes=offset_minutes)
            call_end = call_start + timedelta(seconds=duration)

            rows.append(
                (
                    uuid.uuid4(),
                    uuid.uuid4(),
                    agent_id,
                    call_start.replace(tzinfo=None),
                    call_end.replace(tzinfo=None),
                    duration,
                    random.choice(STATUSES),
                    "sample transcript",
                    round(random.uniform(-1.0, 1.0), 2),
                    ["billing", "support"],
                )
            )

    return rows


def main() -> int:
    report_date = datetime.now(timezone.utc).date() - timedelta(days=1)
    client = get_client()

    rows = build_rows(report_date)
    client.insert(
        "conversations",
        rows,
        column_names=[
            "customer_id",
            "conversation_id",
            "agent_id",
            "call_start",
            "call_end",
            "call_duration_sec",
            "call_status",
            "transcript",
            "sentiment_score",
            "keywords",
        ],
    )

    print(f"Inserted {len(rows)} rows for report date {report_date}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
