"""
payment_sender.py – Payment Gateway Webhook Sender

Tính năng:
  - Tạo sự kiện `payment.paid` với `event_id` duy nhất (giữ nguyên qua các lần retry)
  - Ký HMAC-SHA256 trên `timestamp + "." + raw_body`
  - Gửi webhook tới Merchant và tự động retry theo Exponential Backoff + Jitter
    khi gặp HTTP 500/502/503/504 hoặc lỗi kết nối/timeout
  - Dừng ngay khi nhận HTTP 200 OK (hoặc lỗi client 4xx không thể retry)
"""

import argparse
import hashlib
import hmac
import json
import logging
import os
import random
import time
import uuid
from datetime import datetime, timezone

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [SENDER] %(levelname)s %(message)s",
)
log = logging.getLogger("payment_sender")

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "whsec_demo_secret_2026")
DEFAULT_URL = "http://localhost:8011/webhooks/payment"
RETRYABLE_STATUS_CODES = {500, 502, 503, 504}


def build_payment_paid_event(
    event_id: str,
    order_id: str = "ORD-2026-0042",
    amount: int = 500000,
) -> dict:
    """Tạo payload JSON chuẩn cho sự kiện payment.paid."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "event_id": event_id,
        "event_type": "payment.paid",
        "created_at": now_iso,
        "api_version": "2026-12-01",
        "data": {
            "payment_id": f"pay_{uuid.uuid4().hex[:10]}",
            "order_id": order_id,
            "amount": amount,
            "currency": "VND",
            "status": "paid",
            "paid_at": now_iso,
        },
    }


def sign_payload(raw_body: bytes, secret: str, timestamp: str | None = None) -> tuple[str, str]:
    """Sinh timestamp và chữ ký HMAC-SHA256 dạng sha256=<hex>"""
    ts = timestamp or str(int(time.time()))
    signed_payload = f"{ts}.".encode("utf-8") + raw_body
    mac = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return ts, f"sha256={mac}"


def send_with_retry(
    url: str,
    payload: dict,
    secret: str = WEBHOOK_SECRET,
    max_retries: int = 4,
    base_delay: float = 0.5,
    bad_signature: bool = False,
) -> requests.Response | None:
    """Gửi webhook với Exponential Backoff + Jitter."""
    raw_body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    event_id = payload["event_id"]

    for attempt in range(max_retries + 1):
        ts, sig = sign_payload(raw_body, secret)
        if bad_signature:
            sig = "sha256=0000000000000000000000000000000000000000000000000000000000000000"

        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Id": event_id,
            "X-Webhook-Timestamp": ts,
            "X-Webhook-Signature": sig,
        }

        try:
            log.info("Attempt %d/%d: POST %s (event_id=%s)", attempt + 1, max_retries + 1, url, event_id)
            resp = requests.post(url, data=raw_body, headers=headers, timeout=5)
            log.info("Response HTTP %d: %s", resp.status_code, resp.text.strip())

            if resp.status_code == 200:
                log.info("Delivery succeeded on attempt %d.", attempt + 1)
                return resp

            if resp.status_code not in RETRYABLE_STATUS_CODES:
                log.warning("Non-retryable status %d. Stopping.", resp.status_code)
                return resp

        except requests.RequestException as exc:
            log.warning("Request error on attempt %d: %s", attempt + 1, exc)

        if attempt < max_retries:
            delay = base_delay * (2 ** attempt) + random.uniform(0, 0.25)
            log.info("Retrying in %.2fs (Exponential Backoff + Jitter)...", delay)
            time.sleep(delay)

    log.error("Max retries exhausted. Moving event_id=%s to DLQ.", event_id)
    return None


def main():
    parser = argparse.ArgumentParser(description="Payment Webhook Sender")
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--event-id", default=f"evt_{uuid.uuid4()}")
    parser.add_argument("--order-id", default="ORD-2026-0042")
    parser.add_argument("--amount", type=int, default=500000)
    parser.add_argument("--max-retries", type=int, default=4)
    parser.add_argument("--base-delay", type=float, default=0.5)
    parser.add_argument("--bad-signature", action="store_true")
    parser.add_argument("--duplicate-test", action="store_true", help="Gửi lại lần 2 cùng event_id sau khi thành công")
    args = parser.parse_args()

    payload = build_payment_paid_event(args.event_id, args.order_id, args.amount)
    resp = send_with_retry(
        url=args.url,
        payload=payload,
        max_retries=args.max_retries,
        base_delay=args.base_delay,
        bad_signature=args.bad_signature,
    )

    if args.duplicate_test and resp is not None and resp.status_code == 200:
        log.info("--- Sending duplicate webhook with same event_id=%s ---", args.event_id)
        send_with_retry(
            url=args.url,
            payload=payload,
            max_retries=0,
            base_delay=args.base_delay,
        )


if __name__ == "__main__":
    main()
