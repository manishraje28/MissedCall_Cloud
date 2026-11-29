"""MissedCall Cloud Ingest Lambda (Arm64, Python 3.12).

Handles POST /webhook from the CloudFront Web Emulator, TextBee Android SIM
gateway, or Exotel Missed-Call Passthru. Normalizes E.164 phone numbers,
enforces atomic DynamoDB daily rate limits, enqueues to SQS Standard, and
returns HTTP 202 Accepted immediately.
"""

from __future__ import annotations

import base64
import hmac
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import boto3

REGION = os.environ.get("AWS_REGION", "ap-south-1")
DDB_TABLE = os.environ["DDB_TABLE_NAME"]
SQS_QUEUE_URL = os.environ["SQS_QUEUE_URL"]
DEMO_EMULATOR_PHONE = "+910000000000"
REAL_DAILY_LIMIT = 15
DEMO_DAILY_LIMIT = 200
TEXTBEE_TEST_DAILY_LIMIT = 60
TEXTBEE_TEST_COMMANDS = {
    "KANDA LASALGAON", "TOMATO PUNE", "POTATO VASHI", "TOMATO VASHI",
    "RAIL CENTRAL", "RAIL HARBOUR", "PANI WARD 4", "PANI BMC",
    "ASK PM KISAN", "ASK MAHADBT",
    "HELP",
    "HOW MUCH", "HOW DO I APPLY", "HOW TO APPLY", "HOW DO I DO EKYC", "HOW TO DO EKYC",
    "SOURCE", "WHEN", "WHEN WAS IT UPDATED", "WHAT ABOUT PUNE", "WHAT ABOUT VASHI",
    "WHAT ABOUT LASALGAON", "WHAT ABOUT HARBOUR", "WHAT ABOUT CENTRAL",
}

# Initialized outside handler for Lambda warm-start reuse
ddb = boto3.resource("dynamodb", region_name=REGION).Table(DDB_TABLE)
sqs = boto3.client("sqs", region_name=REGION)


def normalize_e164(raw_phone: str) -> str:
    """Normalize Indian phone numbers to +91XXXXXXXXXX E.164 format."""
    digits = re.sub(r"\D", "", raw_phone or "")
    if not digits:
        return DEMO_EMULATOR_PHONE
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    if raw_phone.strip().startswith("+"):
        return f"+{digits}"
    return f"+{digits}"


def json_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type,x-api-key",
        },
        "body": json.dumps(body),
    }


def check_and_increment_rate_limit(phone_e164: str, *, textbee_test: bool = False) -> tuple[bool, int, int]:
    """Atomically increment per-number daily counter in DynamoDB."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ttl_epoch = int(time.time()) + 86400
    if textbee_test:
        limit = TEXTBEE_TEST_DAILY_LIMIT
        rate_key = f"RATE#TEXTBEE_TEST#{phone_e164}"
    else:
        limit = DEMO_DAILY_LIMIT if phone_e164 == DEMO_EMULATOR_PHONE else REAL_DAILY_LIMIT
        rate_key = f"RATE#{phone_e164}"

    resp = ddb.update_item(
        Key={"PK": rate_key, "SK": f"DAY#{today}"},
        UpdateExpression="ADD query_count :inc SET expires_at = if_not_exists(expires_at, :ttl)",
        ExpressionAttributeValues={":inc": 1, ":ttl": ttl_epoch},
        ReturnValues="UPDATED_NEW",
    )
    count = int(resp["Attributes"]["query_count"])
    return count <= limit, count, limit


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    method = event.get("requestContext", {}).get("http", {}).get("method", "POST")
    if method == "OPTIONS":
        return json_response(200, {"status": "ok"})

    try:
        raw_body = event.get("body") or "{}"
        provider_route = event.get("routeKey") == "POST /webhook/textbee"
        if provider_route:
            secret = os.environ.get("TEXTBEE_WEBHOOK_SECRET", "")
            signature_header = (event.get("headers") or {}).get("x-textbee-signature", "")
            if not secret or not signature_header:
                return json_response(401, {"error": "Invalid signature"})
            try:
                raw_body = base64.b64decode(raw_body, validate=True) if event.get("isBase64Encoded") else raw_body.encode()
                parts = dict(part.strip().split("=", 1) for part in signature_header.split(","))
                timestamp = parts["t"]
                signature = parts["v1"].encode("ascii")
                if abs(time.time() - int(timestamp)) > 300:
                    return json_response(401, {"error": "Invalid signature"})
                expected = hmac.digest(secret.encode(), timestamp.encode() + b"." + raw_body, "sha256").hex().encode()
                if not hmac.compare_digest(expected, signature):
                    return json_response(401, {"error": "Invalid signature"})
                raw_body = raw_body.decode()
            except (AttributeError, KeyError, ValueError):
                return json_response(401, {"error": "Invalid signature"})
        payload = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
    except json.JSONDecodeError:
        return json_response(400, {"error": "Invalid JSON payload"})

    if not isinstance(payload, dict):
        return json_response(400, {"error": "Expected a JSON object"})

    # Support Web Emulator, TextBee (sender/message), and Exotel (From/Body)
    raw_phone = payload.get("sender", "") if provider_route else (
        payload.get("phone") or payload.get("sender") or payload.get("From") or DEMO_EMULATOR_PHONE
    )
    phone_e164 = normalize_e164(str(raw_phone))
    sms_id = None
    if provider_route:
        sms_id = payload.get("smsId")
        provider_command = " ".join(str(payload.get("message", "")).upper().split()).rstrip("?.! ")
        if (
            payload.get("webhookEvent") != "MESSAGE_RECEIVED"
            or not os.environ.get("TEXTBEE_DEVICE_ID")
            or payload.get("deviceId") != os.environ["TEXTBEE_DEVICE_ID"]
            or phone_e164 != os.environ.get("TEXTBEE_TEST_PHONE")
            or not isinstance(sms_id, str)
            or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", sms_id)
            or provider_command not in TEXTBEE_TEST_COMMANDS
        ):
            return json_response(200, {"status": "IGNORED"})

    channel = str(payload.get("channel") or ("MISSED_CALL" if payload.get("CallSid") else "EMULATOR")).upper()
    if channel not in {"SMS", "MISSED_CALL", "EMULATOR"}:
        channel = "EMULATOR"
    if provider_route:
        channel = "SMS"

    text = str(payload.get("text") or payload.get("message") or payload.get("Body") or "KANDA LASALGAON").strip()
    lang = str(payload.get("lang") or "mr-latn").strip()
    if lang not in {"mr-latn", "hi-latn", "en", "mr-deva", "hi-deva"}:
        lang = "mr-latn"

    simulate_rupee_trap = bool(payload.get("simulate_rupee_trap", False))
    if provider_route:
        text = provider_command
        lang = "mr-latn"
        simulate_rupee_trap = False

    allowed, count, limit = check_and_increment_rate_limit(phone_e164, textbee_test=provider_route)
    if not allowed:
        return json_response(
            429,
            {
                "error": "Daily query limit exceeded",
                "limit": limit,
                "count": count,
            },
        )

    trace_id = uuid.uuid4().hex[:12]
    sqs_msg = {
        "trace_id": trace_id,
        "phone": phone_e164,
        "channel": channel,
        "text": text[:160],
        "lang": lang,
        "simulate_rupee_trap": simulate_rupee_trap,
        "ingested_at": int(time.time() * 1000),
    }
    if sms_id:
        sqs_msg["textbee_sms_id"] = sms_id

    sqs_resp = sqs.send_message(
        QueueUrl=SQS_QUEUE_URL,
        MessageBody=json.dumps(sqs_msg),
    )

    return json_response(
        202,
        {
            "status": "QUEUED",
            "trace_id": trace_id,
            "sqs_message_id": sqs_resp.get("MessageId", ""),
        },
    )
