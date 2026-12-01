#!/usr/bin/env bash
echo "Generating traffic to populate RED metrics..."
for i in $(seq 1 100); do
  curl -s -X POST http://localhost:8023/orders \
    -H "Content-Type: application/json" \
    -d "{\"item\":\"product-$i\"}" > /dev/null &
  if (( i % 10 == 0 )); then
    wait
    echo "  Sent $i requests..."
  fi
done
wait
echo "Done! Open Grafana at http://localhost:3000 (admin/admin)"
echo "Dashboard: BTVN3 – RED Dashboard"
