# BTVN1 – GitHub Actions CI/CD

## Mô tả
- Dockerfile multi-stage (build + test → runtime non-root)
- GitHub Actions workflow: test → build → push image tag `${github.sha}`

## Chạy local
```bash
pip install -r requirements.txt
python app.py
pytest tests/ -v
```

## Docker
```bash
docker build -t btvn1-api .
docker run -p 8000:8000 btvn1-api
curl http://localhost:8000/healthz
```

## CI/CD
Push lên branch `main` → GitHub Actions tự động:
1. Chạy pytest
2. Build Docker image
3. Push lên `ghcr.io` với tag = git SHA commit
