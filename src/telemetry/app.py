"""MissedCall Cloud Telemetry & Health Lambda (Arm64, Python 3.12).

Serves:
  - GET /traces?limit=20&date=YYYY-MM-DD
  - GET /health
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

REGION = os.environ.get("AWS_REGION", "ap-south-1")
DDB_TABLE = os.environ["DDB_TABLE_NAME"]
SMS_MODE = os.environ.get("SMS_MODE", "EMULATOR_ONLY")

ddb = boto3.resource("dynamodb", region_name=REGION).Table(DDB_TABLE)


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def json_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type,x-api-key",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    raw_path = event.get("rawPath") or event.get("requestContext", {}).get("http", {}).get("path", "/traces")
    if raw_path.endswith("/health"):
        return json_response(
            200,
            {
                "status": "ok",
                "region": REGION,
                "sms_mode": SMS_MODE,
                "model": "apac.amazon.nova-micro-v1:0",
            },
        )

    qs = event.get("queryStringParameters") or {}
    try:
        limit = min(50, max(1, int(qs.get("limit", 20))))
    except ValueError:
        limit = 20

    date_str = qs.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    resp = ddb.query(
        KeyConditionExpression=Key("PK").eq(f"TRACE#{date_str}"),
        ScanIndexForward=False,
        Limit=limit,
    )
    items = resp.get("Items", [])

    total = len(items)
    hits = sum(1 for it in items if it.get("cache_hit"))
    avg_latency = round(sum(float(it.get("latency_ms", 0)) for it in items) / total, 1) if total else 0
    segments_saved = sum(int(it.get("saved_segments_vs_raw", 0)) for it in items)
    total_cost_inr = round(sum(float(it.get("cost_inr", 0)) for it in items), 5)

    return json_response(
        200,
        {
            "date": date_str,
            "traces": items,
            "stats": {
                "total_queries": total,
                "cache_hit_rate": round((hits / total) * 100, 1) if total else 0.0,
                "avg_latency_ms": avg_latency,
                "total_segments_saved": segments_saved,
                "estimated_aws_cost_inr": total_cost_inr,
            },
        },
    )
