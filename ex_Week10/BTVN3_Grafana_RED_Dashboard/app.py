"""BTVN3 – Flask API with Prometheus RED metrics for Grafana dashboard."""
import random, time
from flask import Flask, request, jsonify
from prometheus_flask_instrumentator import PrometheusMetrics

app = Flask(__name__)
metrics = PrometheusMetrics(app)

ORDERS = []

@app.route("/orders", methods=["POST"])
def create_order():
    time.sleep(random.uniform(0.01, 0.4))
    data = request.get_json(silent=True) or {}
    order = {"id": len(ORDERS) + 1, "item": data.get("item", "default"), "status": "created"}
    ORDERS.append(order)
    if random.random() < 0.05:
        return jsonify({"error": "internal error"}), 500
    return jsonify(order), 201

@app.route("/orders", methods=["GET"])
def list_orders():
    return jsonify(ORDERS), 200

@app.route("/orders/<int:oid>", methods=["GET"])
def get_order(oid):
    if oid < 1 or oid > len(ORDERS):
        return jsonify({"error": "not found"}), 404
    return jsonify(ORDERS[oid - 1]), 200

@app.route("/health")
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8023)
