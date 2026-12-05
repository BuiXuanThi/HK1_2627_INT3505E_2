"""
webhook_receiver.py – Merchant Webhook Receiver (cổng 8011)

Tính năng:
  1. Xác thực chống Replay Attack qua header X-Webhook-Timestamp (lệch tối đa 5 phút)
  2. Xác thực chữ ký HMAC-SHA256 qua header X-Webhook-Signature
  3. Chống xử lý trùng sự kiện (Idempotency) theo event_id
  4. Giả lập lỗi HTTP 500 ở lần gọi đầu tiên của một event_id (demo retry)
  5. Endpoint GET /ledger để kiểm chứng doanh thu không bị cộng trùng
"""

import hashlib
import hmac
import logging
import os
import time
from threading import Lock

from flask import Flask, jsonify, request

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [RECEIVER] %(levelname)s %(message)s",
)
log = logging.getLogger("webhook_receiver")

app = Flask(__name__)

WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "whsec_demo_secret_2026")
REPLAY_TOLERANCE_SECONDS = 300  # 5 phút
SIMULATE_FIRST_FAIL_DEFAULT = os.environ.get("SIMULATE_FIRST_FAIL", "1") == "1"

# Lưu trạng thái in-memory (có Lock để an toàn khi concurrent)
_lock = Lock()
seen_first_failure: set[str] = set()
processed_events: set[str] = set()
ledger = {
    "total_revenue": 0,
    "transactions": [],
}


def verify_signature(timestamp_str: str, raw_body: bytes, signature_header: str) -> tuple[bool, str]:
    """Kiểm tra timestamp (chống replay) và chữ ký HMAC-SHA256."""
    if not timestamp_str or not signature_header:
        return False, "missing X-Webhook-Timestamp or X-Webhook-Signature"

    try:
        ts = int(timestamp_str)
    except ValueError:
        return False, "invalid X-Webhook-Timestamp"

    now = int(time.time())
    if abs(now - ts) > REPLAY_TOLERANCE_SECONDS:
        return False, "timestamp outside replay tolerance window"

    signed_payload = f"{timestamp_str}.".encode("utf-8") + raw_body
    expected_mac = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()
    expected_header = f"sha256={expected_mac}"

    if not hmac.compare_digest(expected_header, signature_header):
        return False, "invalid signature"

    return True, "ok"


@app.route("/webhooks/payment", methods=["POST"])
def receive_payment_webhook():
    raw_body = request.get_data()
    ts_header = request.headers.get("X-Webhook-Timestamp", "")
    sig_header = request.headers.get("X-Webhook-Signature", "")

    # Bước 1 & 2: Xác thực Timestamp & Chữ ký HMAC
    ok, reason = verify_signature(ts_header, raw_body, sig_header)
    if not ok:
        log.warning("Auth failed: %s", reason)
        return jsonify({"error": reason}), 401

    payload = request.get_json(silent=True)
    if not payload or "event_id" not in payload:
        return jsonify({"error": "invalid payload: missing event_id"}), 400

    event_id = payload["event_id"]
    event_type = payload.get("event_type", "")

    # Cho phép bật/tắt giả lập lỗi lần đầu qua query param ?simulate_first_fail=true|false
    sim_param = request.args.get("simulate_first_fail")
    if sim_param is not None:
        simulate_first_fail = sim_param.lower() in ("1", "true", "yes")
    else:
        simulate_first_fail = SIMULATE_FIRST_FAIL_DEFAULT

    with _lock:
        # Giả lập sự cố Merchant sập ở lần gọi đầu tiên của event_id này
        if simulate_first_fail and event_id not in seen_first_failure:
            seen_first_failure.add(event_id)
            log.error("Simulated 500 error on first delivery for event_id=%s", event_id)
            return jsonify({
                "error": "simulated merchant server crash",
                "event_id": event_id,
            }), 500

        # Bước 3: Kiểm tra Idempotency (chống trùng sự kiện)
        if event_id in processed_events:
            log.info("Duplicate event ignored: event_id=%s", event_id)
            return jsonify({
                "status": "duplicate_ignored",
                "message": "Duplicate event ignored",
                "event_id": event_id,
            }), 200

        # Bước 4: Xử lý nghiệp vụ & ghi nhận event_id nguyên tử
        data = payload.get("data", {})
        amount = data.get("amount", 0)
        order_id = data.get("order_id")

        if event_type == "payment.paid":
            ledger["total_revenue"] += amount
            ledger["transactions"].append({
                "event_id": event_id,
                "payment_id": data.get("payment_id"),
                "order_id": order_id,
                "amount": amount,
                "currency": data.get("currency", "VND"),
            })

        processed_events.add(event_id)
        log.info(
            "Processed event_id=%s order_id=%s amount=%s total_revenue=%s",
            event_id, order_id, amount, ledger["total_revenue"],
        )

    return jsonify({
        "status": "processed",
        "event_id": event_id,
        "total_revenue": ledger["total_revenue"],
    }), 200


@app.route("/ledger", methods=["GET"])
def get_ledger():
    with _lock:
        return jsonify({
            "total_revenue": ledger["total_revenue"],
            "transaction_count": len(ledger["transactions"]),
            "processed_event_ids": sorted(processed_events),
            "transactions": list(ledger["transactions"]),
        }), 200


@app.route("/ledger/reset", methods=["POST"])
def reset_ledger():
    with _lock:
        seen_first_failure.clear()
        processed_events.clear()
        ledger["total_revenue"] = 0
        ledger["transactions"].clear()
    return jsonify({"status": "reset"}), 200


@app.route("/healthz", methods=["GET"])
def healthz():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8011)
