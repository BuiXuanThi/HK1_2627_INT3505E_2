"""
app_secure.py – Nâng cấp với 4 lớp bảo vệ:
  1. Secrets từ os.environ (SECRET_KEY, JWT_SECRET)
  2. Flask-Talisman (security headers)
  3. Flask-Limiter + Redis (rate limiting)
  4. JWT auth + input validation
"""
import os, re
from flask import Flask, request, jsonify, g
from flask_talisman import Talisman
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import jwt as pyjwt
from datetime import datetime, timedelta, timezone
from functools import wraps

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
JWT_SECRET = os.environ.get("JWT_SECRET", "jwt-secret-change-me")
JWT_ALG = "HS256"

# ── Lớp 2: Talisman ─────────────────────────────────────────────────
Talisman(app, force_https=False)   # force_https=False cho dev local

# ── Lớp 3: Rate Limiter ─────────────────────────────────────────────
REDIS_URL = os.environ.get("REDIS_URL", "memory://")
limiter = Limiter(
    get_remote_address,
    app=app,
    storage_uri=REDIS_URL,
    default_limits=["200 per hour"],
)

ITEMS = []

# ── Lớp 4a: JWT helpers ─────────────────────────────────────────────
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

# ── Token endpoint (dev) ─────────────────────────────────────────────
@app.route("/token", methods=["POST"])
@limiter.limit("5 per minute")
def get_token():
    data = request.get_json(silent=True) or {}
    sub = data.get("username", "demo")
    payload = {
        "sub": sub,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }
    token = pyjwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)
    return jsonify({"token": token}), 200

# ── Lớp 4b: Validate name ───────────────────────────────────────────
def validate_item(data):
    name = data.get("name")
    if not name or not isinstance(name, str):
        return "name is required and must be a string"
    if not 1 <= len(name.strip()) <= 64:
        return "name must be 1-64 characters"
    if not re.match(r"^[\w\s\-]+$", name):
        return "name contains invalid characters"
    return None

@app.route("/items", methods=["POST"])
@limiter.limit("10 per minute")
@jwt_required
def create_item():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    err = validate_item(data)
    if err:
        return jsonify({"error": err}), 422
    ITEMS.append({"name": data["name"].strip(), "created_by": g.user})
    return jsonify({"item": ITEMS[-1], "total": len(ITEMS)}), 201

@app.route("/items", methods=["GET"])
@jwt_required
def list_items():
    return jsonify(ITEMS), 200

@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8011)
