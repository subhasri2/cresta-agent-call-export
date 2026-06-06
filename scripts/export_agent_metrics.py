#!/usr/bin/env python3
"""
Daily export: per-agent average and 90th-percentile call duration.

Reads from ClickHouse `conversations`, writes a CSV, uploads to S3.
"""

from __future__ import annotations

import csv
import io
import logging
import os
import sys
from datetime import date, datetime, timedelta, timezone

import boto3
import clickhouse_connect

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

QUERY = """
SELECT
    agent_id,
    avg(call_duration_sec) AS avg_call_duration_sec,
    quantile(0.9)(call_duration_sec) AS p90_call_duration_sec,
    count() AS call_count
FROM conversations
WHERE call_start >= %(start_ts)s
  AND call_start < %(end_ts)s
GROUP BY agent_id
ORDER BY agent_id
"""


def parse_report_date(value: str | None) -> date:
    if not value:
        return datetime.now(timezone.utc).date() - timedelta(days=1)
    return date.fromisoformat(value)


def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host=os.environ["CLICKHOUSE_HOST"],
        port=int(os.environ.get("CLICKHOUSE_PORT", "8123")),
        username=os.environ.get("CLICKHOUSE_USER", "default"),
        password=os.environ.get("CLICKHOUSE_PASSWORD", ""),
        database=os.environ.get("CLICKHOUSE_DATABASE", "default"),
        secure=os.environ.get("CLICKHOUSE_SECURE", "false").lower() == "true",
    )


def fetch_metrics(client, report_date: date) -> list[dict]:
    start = datetime.combine(report_date, datetime.min.time(), tzinfo=timezone.utc)
    end = start + timedelta(days=1)

    result = client.query(
        QUERY,
        parameters={"start_ts": start, "end_ts": end},
    )

    columns = result.column_names
    rows = [dict(zip(columns, row)) for row in result.result_rows]
    logger.info("Fetched metrics for %d agents on %s", len(rows), report_date)
    return rows


def rows_to_csv(rows: list[dict], report_date: date) -> str:
    fieldnames = [
        "report_date",
        "agent_id",
        "avg_call_duration_sec",
        "p90_call_duration_sec",
        "call_count",
    ]

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()

    for row in rows:
        writer.writerow(
            {
                "report_date": report_date.isoformat(),
                "agent_id": str(row["agent_id"]),
                "avg_call_duration_sec": round(float(row["avg_call_duration_sec"]), 2),
                "p90_call_duration_sec": round(float(row["p90_call_duration_sec"]), 2),
                "call_count": int(row["call_count"]),
            }
        )

    return buffer.getvalue()


def write_local_csv(csv_body: str, report_date: date) -> str:
    output_dir = os.environ["LOCAL_OUTPUT_DIR"]
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, f"agent_call_metrics_{report_date.isoformat()}.csv")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(csv_body)
    logger.info("Wrote report to %s", path)
    return path


def upload_to_s3(csv_body: str, report_date: date) -> str:
    bucket = os.environ["S3_BUCKET"]
    prefix = os.environ.get("S3_PREFIX", "agent-call-metrics").strip("/")
    key = f"{prefix}/agent_call_metrics_{report_date.isoformat()}.csv"

    session = boto3.Session(
        aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
        region_name=os.environ.get("AWS_REGION", "us-east-1"),
    )
    s3 = session.client("s3")
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=csv_body.encode("utf-8"),
        ContentType="text/csv",
    )

    s3_uri = f"s3://{bucket}/{key}"
    logger.info("Uploaded report to %s", s3_uri)
    return s3_uri


def main() -> int:
    if not os.environ.get("CLICKHOUSE_HOST"):
        logger.error("Missing required environment variable: CLICKHOUSE_HOST")
        return 1

    use_local_output = bool(os.environ.get("LOCAL_OUTPUT_DIR"))
    if not use_local_output and not os.environ.get("S3_BUCKET"):
        logger.error("Set S3_BUCKET for production export, or LOCAL_OUTPUT_DIR for local demo")
        return 1

    report_date = parse_report_date(os.environ.get("REPORT_DATE"))
    logger.info("Generating report for %s (UTC)", report_date)

    client = get_clickhouse_client()
    rows = fetch_metrics(client, report_date)

    if not rows:
        logger.warning("No conversations found for %s; writing empty CSV", report_date)

    csv_body = rows_to_csv(rows, report_date)
    if use_local_output:
        write_local_csv(csv_body, report_date)
    else:
        upload_to_s3(csv_body, report_date)
    return 0


if __name__ == "__main__":
    sys.exit(main())
