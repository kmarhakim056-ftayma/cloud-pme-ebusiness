import hmac
import os
import time
from contextlib import contextmanager
from datetime import datetime
from functools import wraps

import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request

app = Flask(__name__)

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
INTERNAL_TOKEN = os.getenv("INTERNAL_TOKEN", "")


def require_secret(secret, header):
    """Protège une route : l'en-tête HTTP `header` doit contenir `secret`.

    - Si le secret n'est pas configuré, la route refuse tout (fermée par défaut).
    - hmac.compare_digest : comparaison à temps constant (anti attaque par timing).
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            provided = request.headers.get(header, "")
            if not secret or not hmac.compare_digest(provided.encode(), secret.encode()):
                return jsonify(error="Non autorisé"), 401
            return view(*args, **kwargs)

        return wrapper

    return decorator

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://pme:pme_password@notifications-db:5432/notifications"
)


@contextmanager
def db():
    """Connexion PostgreSQL : commit automatique, rollback en cas d'erreur."""
    conn = psycopg2.connect(DATABASE_URL, connect_timeout=5)
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                yield cur
    finally:
        conn.close()


def init(retries=15, delay=2):
    for attempt in range(1, retries + 1):
        try:
            with db() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(1003)")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS notifications (
                        id SERIAL PRIMARY KEY,
                        email TEXT NOT NULL,
                        message TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                """)
            return
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


@app.get("/health")
def health():
    try:
        with db() as cur:
            cur.execute("SELECT 1")
    except psycopg2.Error:
        return jsonify(status="error", service="notifications", database="indisponible"), 503
    return jsonify(status="ok", service="notifications", database="postgresql")


@app.post("/notify")
@require_secret(INTERNAL_TOKEN, "X-Internal-Token")
def notify():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    email = data.get("email")
    message = data.get("message")

    if not isinstance(email, str) or "@" not in email:
        return jsonify(error="Email invalide"), 400

    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Message obligatoire"), 400

    with db() as cur:
        cur.execute(
            """
            INSERT INTO notifications(email, message, created_at)
            VALUES (%s, %s, %s) RETURNING id
            """,
            (email, message, datetime.now().isoformat()),
        )
        notification_id = cur.fetchone()["id"]

    print(f"[NOTIFICATION] -> {email} : {message}", flush=True)

    return jsonify(status="envoyée", notification_id=notification_id), 201


@app.get("/notifications")
@require_secret(ADMIN_API_KEY, "X-API-Key")
def list_notifications():
    with db() as cur:
        cur.execute("SELECT * FROM notifications ORDER BY id DESC")
        rows = cur.fetchall()
    return jsonify(rows)


init()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
