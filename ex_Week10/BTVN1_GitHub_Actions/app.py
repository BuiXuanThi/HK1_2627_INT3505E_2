"""BTVN1 – Flask API for GitHub Actions CI/CD."""
from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200

@app.route("/")
def index():
    return jsonify({"service": "btvn1-api", "version": "1.0.0"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
