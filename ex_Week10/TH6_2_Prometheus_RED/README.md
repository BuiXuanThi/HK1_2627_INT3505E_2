# TH6.2 – Prometheus RED Metrics

## RED Metrics
| Metric | Ý nghĩa |
|--------|---------|
| **R**ate | `rate(flask_http_request_total[5m])` |
| **E**rror | `rate(flask_http_request_total{status=~"5.."}[5m])` |
| **D**uration | `histogram_quantile(0.95, rate(flask_http_request_duration_seconds_bucket[5m]))` |

## Chạy
```bash
docker compose up --build
```
- Flask API: http://localhost:8012
- Prometheus: http://localhost:9091

## Test
```bash
# Health check
curl -i http://localhost:8012/health

# Tạo orders
curl -i -X POST http://localhost:8012/orders \
  -H "Content-Type: application/json" \
  -d '{"item":"widget"}'

# Xem raw metrics
curl http://localhost:8012/metrics

# Tạo traffic
for i in $(seq 1 50); do
  curl -s -X POST http://localhost:8012/orders \
    -H "Content-Type: application/json" \
    -d "{\"item\":\"item-$i\"}" &
done
wait
```

## Alert Rule
- **ApiP95High**: Cảnh báo khi P95 latency POST /orders > 1s liên tục 5 phút.
