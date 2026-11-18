import os, sqlite3
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)
DB = os.getenv("DB_PATH", "/data/commandes.db")
CATALOGUE_URL = os.getenv("CATALOGUE_URL", "http://catalogue:5001")
NOTIFY_URL = os.getenv("NOTIFY_URL", "http://notifications:5003")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER, quantity INTEGER,
            total REAL, email TEXT)""")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/orders")
def list_orders():
    rows = db().execute("SELECT * FROM orders").fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/orders")
def create_order():
    d = request.get_json()
    # 1) Appel au service Catalogue
    r = requests.get(f"{CATALOGUE_URL}/products/{d['product_id']}", timeout=5)
    if r.status_code != 200:
        return jsonify(error="Produit introuvable"), 404
    product = r.json()
    if product["stock"] < d["quantity"]:
        return jsonify(error="Stock insuffisant"), 400
    total = product["price"] * d["quantity"]

    # 2) Enregistrement de la commande
    with db() as c:
        cur = c.execute("INSERT INTO orders(product_id,quantity,total,email) VALUES(?,?,?,?)",
                        (d["product_id"], d["quantity"], total, d["email"]))
    order_id = cur.lastrowid

    # 3) Appel au service Notifications
    requests.post(f"{NOTIFY_URL}/notify", timeout=5, json={
        "email": d["email"],
        "message": f"Commande n°{order_id} confirmée : {total} TND"})
    return jsonify(order_id=order_id, total=total), 201

init()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)