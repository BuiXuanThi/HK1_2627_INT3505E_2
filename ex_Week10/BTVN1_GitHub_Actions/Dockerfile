# ── Stage 1: Build & Test ──
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt
COPY . .
RUN /opt/venv/bin/pytest tests/ -v

# ── Stage 2: Runtime ──
FROM python:3.12-slim
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/app.py /app/app.py
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH"
USER 65532:65532
EXPOSE 8000
CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:app"]
