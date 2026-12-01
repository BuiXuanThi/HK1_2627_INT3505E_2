"""
Thực hành tổng hợp – Production-grade /api/orders.
Features: PostgreSQL, Redis cache, JWT, rate limit, structured logging,
          /livez, /readyz, /metrics, request_id, input validation.
"""
import os, uuid, re, logging, json, time
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, request, jsonify, g
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from prometheus_flask_instrumentator import PrometheusMetrics
import psycopg2
from psycopg2.extras import RealDictCursor
import redis
import jwt as pyjwt

# ── App setup ────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")
JWT_SECRET = os.environ.get("JWT_SECRET", "jwt-dev-secret")
JWT_ALG = "HS256"

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/orders_db")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# ── Logging (JSON structured) ────────────────────────────────────────
class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
        }
        return json.dumps(log_obj)

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[handler])
logger = logging.getLogger("orders")

# ── Extensions ───────────────────────────────────────────────────────
metrics = PrometheusMetrics(app)
limiter = Limiter(get_remote_address, app=app, storage_uri=REDIS_URL,
                  default_limits=["200 per hour"])

# ── Redis client ─────────────────────────────────────────────────────
try:
    rcache = redis.from_url(REDIS_URL, decode_responses=True)
except Exception:
    rcache = None

# ── DB helpers ───────────────────────────────────────────────────────
def get_db():
    if "db" not in g:
        g.db = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db:
        db.close()

def init_db():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                item VARCHAR(128) NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                status VARCHAR(32) NOT NULL DEFAULT 'pending',
                created_by VARCHAR(128),
                created_at TIMESTAMP DEFAULT NOW(),
                updated_at TIMESTAMP DEFAULT NOW()
            )
        """)
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        logger.warning(f"DB init skipped: {e}")

# ── Middleware: request_id ───────────────────────────────────────────
@app.before_request
def set_request_id():
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))

@app.after_request
def add_request_id_header(response):
    response.headers["X-Request-ID"] = getattr(g, "request_id", "")
    return response

# ── JWT Auth ─────────────────────────────────────────────────────────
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

# ── Health endpoints ─────────────────────────────────────────────────
@app.route("/livez")
def livez():
    return jsonify({"status": "alive"}), 200

@app.route("/readyz")
def readyz():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        conn.close()
        return jsonify({"status": "ready", "db": "ok"}), 200
    except Exception as e:
        return jsonify({"status": "not ready", "db": str(e)}), 503

# ── Validation ───────────────────────────────────────────────────────
def validate_order(data):
    errors = []
    item = data.get("item")
    if not item or not isinstance(item, str) or not 1 <= len(item.strip()) <= 128:
        errors.append("item must be a string of 1-128 chars")
    qty = data.get("quantity", 1)
    if not isinstance(qty, int) or qty < 1 or qty > 10000:
        errors.append("quantity must be integer 1-10000")
    return errors

# ── CRUD /api/orders ─────────────────────────────────────────────────
@app.route("/api/orders", methods=["POST"])
@limiter.limit("30 per minute")
@jwt_required
def create_order():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    errors = validate_order(data)
    if errors:
        return jsonify({"errors": errors}), 422
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO orders (item, quantity, created_by) VALUES (%s, %s, %s) RETURNING *",
        (data["item"].strip(), data.get("quantity", 1), g.user),
    )
    order = dict(cur.fetchone())
    db.commit()
    cur.close()
    # Invalidate cache
    if rcache:
        rcache.delete(f"order:{order['id']}")
    logger.info("order_created", extra={"request_id": g.request_id})
    return jsonify(order), 201

@app.route("/api/orders/<int:oid>", methods=["GET"])
@jwt_required
def get_order(oid):
    # Cache check
    if rcache:
        cached = rcache.get(f"order:{oid}")
        if cached:
            return jsonify(json.loads(cached)), 200
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM orders WHERE id = %s", (oid,))
    order = cur.fetchone()
    cur.close()
    if not order:
        return jsonify({"error": "not found"}), 404
    result = dict(order)
    if rcache:
        rcache.setex(f"order:{oid}", 300, json.dumps(result, default=str))
    return jsonify(result), 200

@app.route("/api/orders/<int:oid>", methods=["PATCH"])
@limiter.limit("20 per minute")
@jwt_required
def update_order(oid):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400
    allowed = {"status"}
    updates = {k: v for k, v in data.items() if k in allowed}
    if not updates:
        return jsonify({"error": "nothing to update"}), 400
    if "status" in updates and updates["status"] not in ("pending", "confirmed", "shipped", "cancelled"):
        return jsonify({"error": "invalid status"}), 422
    db = get_db()
    cur = db.cursor()
    cur.execute("UPDATE orders SET status=%s, updated_at=NOW() WHERE id=%s RETURNING *",
                (updates["status"], oid))
    order = cur.fetchone()
    db.commit()
    cur.close()
    if not order:
        return jsonify({"error": "not found"}), 404
    if rcache:
        rcache.delete(f"order:{oid}")
    return jsonify(dict(order)), 200

# ── Init & Run ───────────────────────────────────────────────────────
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8013)
