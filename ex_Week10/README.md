# Buổi 10 – Service Operation: Thực hành & Bài tập về nhà

## Tổng quan

Thư mục `ex_Week10/` chứa **4 bài thực hành trên lớp** và **3 bài tập về nhà** của Buổi 10 (Service Operation), mỗi bài trong một folder độc lập với code, Dockerfile, docker-compose, và README riêng.

## Cấu trúc thư mục

```
ex_Week10/
├── README.md                           ← (file này)
│
├── TH4_1_CICD_Basic/                   ← TH 4.1: CI/CD cơ bản
├── TH5_4_Security_4Layers/             ← TH 5.4: 4 lớp bảo vệ
├── TH6_2_Prometheus_RED/               ← TH 6.2: Prometheus RED metrics
├── TH_TongHop_Production_Orders/       ← TH tổng hợp: Production API
│
├── BTVN1_GitHub_Actions/               ← BTVN 1: Dockerfile + GitHub Actions
├── BTVN2_API_Auth_Protection/          ← BTVN 2: CRUD + Auth 4 lớp
└── BTVN3_Grafana_RED_Dashboard/        ← BTVN 3: Grafana RED Dashboard
```

## Bảng phân bổ Port (không xung đột)

| Folder | Flask Port | Prometheus | Grafana | Redis | PostgreSQL |
|--------|-----------|------------|---------|-------|------------|
| TH4_1_CICD_Basic | 8000 | – | – | – | – |
| TH5_4_Security_4Layers | 8011 | – | – | 6381 | – |
| TH6_2_Prometheus_RED | 8012 | 9091 | – | – | – |
| TH_TongHop_Production_Orders | 8013 | 9092 | – | 6382 | 5433 |
| BTVN1_GitHub_Actions | 8000* | – | – | – | – |
| BTVN2_API_Auth_Protection | 8022 | – | – | 6383 | – |
| BTVN3_Grafana_RED_Dashboard | 8023 | 9093 | 3000 | – | – |

> *BTVN1 dùng port 8000 (chạy standalone, không dùng docker-compose cùng lúc với TH4_1)*

## Hướng dẫn chạy từng bài

### Thực hành 4.1 – CI/CD Basic
```bash
cd TH4_1_CICD_Basic
pip install -r requirements.txt
python app.py                    # http://localhost:8000
pytest tests/ -v
curl -i http://localhost:8000/healthz
```

### Thực hành 5.4 – Security 4 Layers
```bash
cd TH5_4_Security_4Layers
docker compose up --build        # http://localhost:8011
bash test_curl.sh                # test 401, 201, 429
```

### Thực hành 6.2 – Prometheus RED
```bash
cd TH6_2_Prometheus_RED
docker compose up --build
curl -i http://localhost:8012/health
curl -X POST http://localhost:8012/orders -H "Content-Type: application/json" -d '{"item":"test"}'
# Prometheus UI: http://localhost:9091
```

### Thực hành Tổng hợp – Production Orders
```bash
cd TH_TongHop_Production_Orders
docker compose up --build
# API: http://localhost:8013
# Prometheus: http://localhost:9092
curl http://localhost:8013/livez
curl http://localhost:8013/readyz
```

### BTVN 1 – GitHub Actions
```bash
cd BTVN1_GitHub_Actions
docker build -t btvn1-api .
docker run -p 8000:8000 btvn1-api
curl http://localhost:8000/healthz
```

### BTVN 2 – API Auth Protection
```bash
cd BTVN2_API_Auth_Protection
docker compose up --build        # http://localhost:8022
bash test_curl.sh                # test CRUD + 4 lớp bảo vệ
```

### BTVN 3 – Grafana RED Dashboard
```bash
cd BTVN3_Grafana_RED_Dashboard
docker compose up --build
bash generate_traffic.sh         # tạo data
# Grafana: http://localhost:3000  (admin/admin)
# Dashboard: "BTVN3 – RED Dashboard"
# Chụp ảnh PNG nộp bài
```

## Dọn dẹp
```bash
# Dừng tất cả các services
cd TH5_4_Security_4Layers && docker compose down
cd ../TH6_2_Prometheus_RED && docker compose down
cd ../TH_TongHop_Production_Orders && docker compose down -v
cd ../BTVN2_API_Auth_Protection && docker compose down
cd ../BTVN3_Grafana_RED_Dashboard && docker compose down
```
