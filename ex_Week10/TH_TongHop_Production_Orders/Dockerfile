# ── Build ──
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ── Runtime ──
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libpq5 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /opt/venv /opt/venv
COPY app.py /app/app.py
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH"
USER 65532:65532
EXPOSE 8013
CMD ["gunicorn", "-b", "0.0.0.0:8013", "-w", "2", "app:app"]
