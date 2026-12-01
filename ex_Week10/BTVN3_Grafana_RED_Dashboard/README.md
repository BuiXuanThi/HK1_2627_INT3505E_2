# BTVN3 – Grafana RED Dashboard

## Mô tả
Flask API + Prometheus + Grafana với dashboard 4 panel RED tự động provisioning.

## Stack
| Service | Port | Mô tả |
|---------|------|-------|
| Flask API | 8023 | App + `/metrics` |
| Prometheus | 9093 | Scrape metrics |
| Grafana | 3000 | Dashboard (admin/admin) |

## 4 Panel RED
1. **Request Rate (R)** – `rate(flask_http_request_total[5m])` by method & endpoint
2. **Error Rate (E)** – `rate(flask_http_request_total{status=~"5.."}[5m])`
3. **Duration P50/P95/P99 (D)** – `histogram_quantile` on request duration
4. **Total Requests** – Stat panel counter

## Alert Rule
- **HighErrorRate**: Error rate > 5% trên `/orders` trong 5 phút liên tục

## Chạy
```bash
docker compose up --build
```

## Tạo traffic để có dữ liệu
```bash
bash generate_traffic.sh
```

## Mở dashboard
1. Truy cập http://localhost:3000 (admin / admin)
2. Vào Dashboards → BTVN3 – RED Dashboard
3. Chụp ảnh PNG nộp bài

## Test
```bash
curl -i http://localhost:8023/health
curl -i -X POST http://localhost:8023/orders -H "Content-Type: application/json" -d '{"item":"test"}'
curl http://localhost:8023/metrics | head -20
```
