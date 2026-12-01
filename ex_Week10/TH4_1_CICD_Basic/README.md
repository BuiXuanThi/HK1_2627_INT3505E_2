# TH4.1 – CI/CD Basic

## Mô tả
Flask API cơ bản với endpoint `GET /healthz`, Dockerfile multi-stage, và GitHub Actions CI/CD pipeline.

## Chạy local
```bash
pip install -r requirements.txt
python app.py          # http://localhost:8000
pytest tests/ -v       # chạy test
```

## Chạy Docker
```bash
docker build -t th41-api .
docker run -p 8000:8000 th41-api
```

## Test
```bash
curl -i http://localhost:8000/healthz
# HTTP/1.1 200 OK
# {"status": "ok"}
```

## CI/CD Pipeline
1. **test** – Cài dependencies, chạy pytest
2. **publish** – Build Docker image, push lên ghcr.io tag SHA
3. **deploy** – SSH vào server, chạy deploy.sh
