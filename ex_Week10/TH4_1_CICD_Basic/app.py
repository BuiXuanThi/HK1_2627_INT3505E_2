"""
TH4.1 – CI/CD cơ bản cho Flask API.
Endpoint GET /healthz trả HTTP 200.
"""
from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200

@app.route("/")
def index():
    return jsonify({"message": "TH4.1 – CI/CD Basic API"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
