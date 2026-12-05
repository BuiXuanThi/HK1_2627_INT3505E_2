#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "=== 1. Start Merchant Webhook Receiver on port 8011 ==="
SIMULATE_FIRST_FAIL=1 python webhook_receiver.py > receiver.log 2>&1 &
RECEIVER_PID=$!
trap 'kill $RECEIVER_PID 2>/dev/null || true' EXIT

# Đợi server sẵn sàng
for i in $(seq 1 15); do
  if curl -sf http://localhost:8011/healthz > /dev/null; then
    break
  fi
  sleep 0.3
done

EVENT_ID="evt_demo_$(date +%s)"

echo ""
echo "=== 2. Run Payment Sender (lần 1 gặp 500 -> tự động retry -> lần 2 nhận 200) ==="
python payment_sender.py --event-id "$EVENT_ID" --amount 500000 --order-id "ORD-DEMO-01" --base-delay 0.5

echo ""
echo "=== 3. Gửi trùng lại cùng event_id ($EVENT_ID) để test Idempotency ==="
python payment_sender.py --event-id "$EVENT_ID" --amount 500000 --order-id "ORD-DEMO-01" --max-retries 0

echo ""
echo "=== 4. Kiểm tra GET /ledger (doanh thu chỉ cộng ĐÚNG 1 lần = 500000) ==="
curl -s http://localhost:8011/ledger
echo ""
echo "=== Receiver Logs ==="
cat receiver.log
