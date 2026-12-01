# Thực hành tổng hợp – Production Orders API

## Features
- **Change Management**: CI/CD pipeline, Dockerfile multi-stage, non-root
- **Security**: JWT auth, rate limiting, input validation, structured logging
- **Monitoring**: Prometheus metrics `/metrics`, health checks `/livez`, `/readyz`

## SLI / SLO
| SLI | SLO | Error Budget (30 ngày) |
|-----|-----|------------------------|
| Availability (2xx+3xx / total) | ≥ 99.5% | 0.5% ≈ 216 phút downtime |
| Latency P95 | ≤ 500ms | ≤ 5% requests > 500ms |
| Error Rate (5xx / total) | ≤ 1% | ≤ 1% requests lỗi server |

## Chạy
```bash
docker compose up --build
```
- API: http://localhost:8013
- Prometheus: http://localhost:9092

## Test
```bash
# Liveness
curl http://localhost:8013/livez

# Readiness
curl http://localhost:8013/readyz

# Lấy token
TOKEN=$(curl -s -X POST http://localhost:8013/token \
  -H "Content-Type: application/json" \
  -d '{"username":"admin"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")

# Tạo order
curl -i -X POST http://localhost:8013/api/orders \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"item":"laptop","quantity":2}'

# Lấy order
curl -i http://localhost:8013/api/orders/1 \
  -H "Authorization: Bearer $TOKEN"

# Cập nhật status
curl -i -X PATCH http://localhost:8013/api/orders/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"status":"confirmed"}'

# Metrics
curl http://localhost:8013/metrics
```
