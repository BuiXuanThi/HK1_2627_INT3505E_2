FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER 65532:65532
EXPOSE 8012
CMD ["gunicorn", "-b", "0.0.0.0:8012", "app:app"]
