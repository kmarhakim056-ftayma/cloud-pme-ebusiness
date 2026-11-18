import os, sqlite3
from datetime import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)
DB = os.getenv("DB_PATH", "/data/notifications.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT, message TEXT, created_at TEXT)""")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.post("/notify")
def notify():
    d = request.get_json()
    with db() as c:
        c.execute("INSERT INTO notifications(email,message,created_at) VALUES(?,?,?)",
                  (d["email"], d["message"], datetime.now().isoformat()))
    print(f"[NOTIFICATION] -> {d['email']} : {d['message']}", flush=True)
    return jsonify(status="envoyée"), 201

@app.get("/notifications")
def list_notifications():
    rows = db().execute("SELECT * FROM notifications").fetchall()
    return jsonify([dict(r) for r in rows])

init()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
