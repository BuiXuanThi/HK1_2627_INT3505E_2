# TH5.4 – Security 4 Layers

## 4 lớp bảo vệ
| Lớp | Công cụ | Mô tả |
|-----|---------|-------|
| 1 | `os.environ` | Secrets không hard-code |
| 2 | Flask-Talisman | Security headers (CSP, HSTS, X-Frame) |
| 3 | Flask-Limiter + Redis | Rate limiting (10 req/min cho POST) |
| 4 | JWT + Validation | Auth token + validate `name` 1-64 ký tự |

## So sánh
- `app_v0.py` – Bản gốc, không bảo mật
- `app_secure.py` – Đã nâng cấp 4 lớp

## Chạy
```bash
docker compose up --build
# hoặc local:
pip install -r requirements.txt
python app_secure.py
```

## Test
```bash
# 401 – không có token
curl -i http://localhost:8011/items

# Lấy token
curl -X POST http://localhost:8011/token \
  -H "Content-Type: application/json" \
  -d '{"username":"tester"}'

# 201 – tạo item
curl -i -X POST http://localhost:8011/items \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"name":"Widget"}'

# 429 – rate limit (gọi liên tục > 10 lần/phút)
bash test_curl.sh
```
