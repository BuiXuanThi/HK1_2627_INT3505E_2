# BTVN2 – API Auth Protection (4 lớp bảo vệ)

## 4 lớp bảo vệ
| Lớp | Công cụ | Chi tiết |
|-----|---------|----------|
| 1 | `os.environ` | SECRET_KEY, JWT_SECRET từ environment |
| 2 | Flask-Talisman | CSP, HSTS, X-Content-Type-Options, X-Frame-Options |
| 3 | Flask-Limiter + Redis | 10 req/min POST, 5 req/min login |
| 4 | JWT + Validation | Bearer token, name 1-64 chars, price ≥ 0 |

## CRUD Endpoints
| Method | Endpoint | Mô tả |
|--------|----------|-------|
| POST | `/token` | Lấy JWT token |
| GET | `/items` | Danh sách items |
| POST | `/items` | Tạo item |
| GET | `/items/<id>` | Chi tiết item |
| PUT | `/items/<id>` | Cập nhật item |
| DELETE | `/items/<id>` | Xoá item |
| GET | `/users` | Danh sách users |

## Chạy
```bash
docker compose up --build    # port 8022
# hoặc
pip install -r requirements.txt
python app.py
```

## Test
```bash
bash test_curl.sh
```
