"""app_v0.py – Bản gốc KHÔNG có bảo mật."""
from flask import Flask, request, jsonify

app = Flask(__name__)

ITEMS = []

@app.route("/items", methods=["POST"])
def create_item():
    data = request.get_json(force=True)
    ITEMS.append(data)
    return jsonify({"item": data, "total": len(ITEMS)}), 201

@app.route("/items", methods=["GET"])
def list_items():
    return jsonify(ITEMS), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8011, debug=True)
