"""
TH6.2 – Prometheus RED metrics với prometheus_flask_exporter.
Endpoints: POST /orders, GET /health
Metrics tự động tại GET /metrics
"""
import random, time
from flask import Flask, request, jsonify
from prometheus_flask_instrumentator import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

ORDERS = []

@app.route("/orders", methods=["POST"])
def create_order():
    # Giả lập latency ngẫu nhiên
    time.sleep(random.uniform(0.01, 0.3))
    data = request.get_json(silent=True) or {}
    order = {"id": len(ORDERS) + 1, "item": data.get("item", "default"), "status": "created"}
    ORDERS.append(order)
    # Giả lập lỗi ngẫu nhiên 5%
    if random.random() < 0.05:
        return jsonify({"error": "internal error"}), 500
    return jsonify(order), 201

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8012)
