import os
import sqlite3

from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

DB = os.getenv("DB_PATH", "/data/notifications.db")


def db():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)

    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


@app.get("/health")
def health():
    return jsonify(status="ok", service="notifications")


@app.post("/notify")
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

    with db() as conn:
        cursor = conn.execute("""
            INSERT INTO notifications(email, message, created_at)
            VALUES (?, ?, ?)
        """, (
            email,
            message,
            datetime.now().isoformat()
        ))

        notification_id = cursor.lastrowid

    print(
        f"[NOTIFICATION] -> {email} : {message}",
        flush=True
    )

    return jsonify(
        status="envoyée",
        notification_id=notification_id
    ), 201


@app.get("/notifications")
def list_notifications():

    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM notifications ORDER BY id DESC"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


init()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
