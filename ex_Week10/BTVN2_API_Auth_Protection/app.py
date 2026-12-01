"""
BTVN2 – API CRUD hoàn chỉnh với 4 lớp bảo vệ.
  1. Secrets từ env
  2. Flask-Talisman
  3. Flask-Limiter + Redis
  4. JWT Auth + Input Validation
Resources: Users, Items
"""
import os, re
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, request, jsonify, g
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import jwt as pyjwt

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")
JWT_SECRET = os.environ.get("JWT_SECRET", "jwt-dev-secret")
JWT_ALG = "HS256"

# ── Lớp 2: Talisman ─────────────────────────────────────────────────
Talisman(app, force_https=False)

# ── Lớp 3: Limiter ──────────────────────────────────────────────────
REDIS_URL = os.environ.get("REDIS_URL", "memory://")
limiter = Limiter(get_remote_address, app=app, storage_uri=REDIS_URL,
                  default_limits=["100 per hour"])

# ── In-memory data ───────────────────────────────────────────────────
USERS = {
    "admin": {"username": "admin", "role": "admin"},
    "user1": {"username": "user1", "role": "user"},
}
ITEMS = []
_item_counter = 0

# ── JWT helpers ──────────────────────────────────────────────────────
def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            return jsonify({"error": "missing token"}), 401
        token = auth.split(" ", 1)[1]
        try:
            payload = pyjwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
            g.user = payload.get("sub", "anonymous")
        except pyjwt.ExpiredSignatureError:
            return jsonify({"error": "token expired"}), 401
        except pyjwt.InvalidTokenError:
            return jsonify({"error": "invalid token"}), 401
        return fn(*args, **kwargs)
    return wrapper

# ── Token ────────────────────────────────────────────────────────────
@app.route("/token", methods=["POST"])
@limiter.limit("5 per minute")
def get_token():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    if username not in USERS:
        return jsonify({"error": "unknown user"}), 401
    payload = {
        "sub": username,
        "role": USERS[username]["role"],
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    token = pyjwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    return jsonify({"token": token}), 200

# ── Validation ───────────────────────────────────────────────────────
def validate_item(data):
    name = data.get("name")
    if not name or not isinstance(name, str):
        return "name is required (string)"
    name = name.strip()
    if not 1 <= len(name) <= 64:
        return "name must be 1-64 characters"
    if not re.match(r"^[\w\s\-]+$", name):
        return "name contains invalid characters"
    price = data.get("price", 0)
    if not isinstance(price, (int, float)) or price < 0:
        return "price must be a non-negative number"
    return None

# ── CRUD /items ──────────────────────────────────────────────────────
@app.route("/items", methods=["POST"])
@limiter.limit("10 per minute")
@jwt_required
def create_item():
    global _item_counter
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    err = validate_item(data)
    if err:
        return jsonify({"error": err}), 422
    _item_counter += 1
    item = {
        "id": _item_counter,
        "name": data["name"].strip(),
        "price": data.get("price", 0),
        "created_by": g.user,
    }
    ITEMS.append(item)
    return jsonify(item), 201

@app.route("/items", methods=["GET"])
@jwt_required
def list_items():
    return jsonify(ITEMS), 200

@app.route("/items/<int:item_id>", methods=["GET"])
@jwt_required
def get_item(item_id):
    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "not found"}), 404
    return jsonify(item), 200

@app.route("/items/<int:item_id>", methods=["PUT"])
@limiter.limit("10 per minute")
@jwt_required
def update_item(item_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    err = validate_item(data)
    if err:
        return jsonify({"error": err}), 422
    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "not found"}), 404
    item["name"] = data["name"].strip()
    item["price"] = data.get("price", item["price"])
    return jsonify(item), 200

@app.route("/items/<int:item_id>", methods=["DELETE"])
@limiter.limit("10 per minute")
@jwt_required
def delete_item(item_id):
    global ITEMS
    item = next((i for i in ITEMS if i["id"] == item_id), None)
    if not item:
        return jsonify({"error": "not found"}), 404
    ITEMS = [i for i in ITEMS if i["id"] != item_id]
    return jsonify({"message": "deleted"}), 200

# ── Users (read-only) ────────────────────────────────────────────────
@app.route("/users", methods=["GET"])
@jwt_required
def list_users():
    return jsonify(list(USERS.values())), 200

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8022)
