import os
import sqlite3
from flask import Flask, jsonify, request

app = Flask(__name__)

DB = os.getenv("DB_PATH", "/data/catalogue.db")


def db():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)

    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                stock INTEGER NOT NULL
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if count == 0:
            conn.executemany("""
                INSERT INTO products(name, price, stock)
                VALUES (?, ?, ?)
            """, [
                ("Savon à l'huile d'olive", 8.5, 100),
                ("Huile essentielle de lavande", 25.0, 50),
                ("Crème au beurre de karité", 18.0, 70)
            ])


@app.get("/health")
def health():
    return jsonify(status="ok", service="catalogue")


@app.get("/products")
def list_products():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM products ORDER BY id"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.get("/products/<int:pid>")
def get_product(pid):
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM products WHERE id = ?",
            (pid,)
        ).fetchone()

    if not row:
        return jsonify(error="Produit introuvable"), 404

    return jsonify(dict(row))


@app.post("/products")
def add_product():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    name = data.get("name")
    price = data.get("price")
    stock = data.get("stock", 0)

    if not isinstance(name, str) or not name.strip():
        return jsonify(error="Nom du produit obligatoire"), 400

    if isinstance(price, bool) or not isinstance(price, (int, float)) or price <= 0:
        return jsonify(error="Prix invalide"), 400

    if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
        return jsonify(error="Stock invalide"), 400

    with db() as conn:
        cursor = conn.execute("""
            INSERT INTO products(name, price, stock)
            VALUES (?, ?, ?)
        """, (name.strip(), price, stock))

        product_id = cursor.lastrowid

    return jsonify(
        message="Produit ajouté avec succès",
        id=product_id
    ), 201


@app.post("/products/<int:pid>/reserve")
def reserve_stock(pid):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    quantity = data.get("quantity")

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify(error="Quantité invalide"), 400

    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")

        product = conn.execute(
            "SELECT * FROM products WHERE id = ?",
            (pid,)
        ).fetchone()

        if not product:
            return jsonify(error="Produit introuvable"), 404

        if product["stock"] < quantity:
            return jsonify(error="Stock insuffisant"), 400

        conn.execute("""
            UPDATE products
            SET stock = stock - ?
            WHERE id = ?
        """, (quantity, pid))

    return jsonify(
        message="Stock réservé avec succès",
        remaining_stock=product["stock"] - quantity
    )


@app.post("/products/<int:pid>/release")
def release_stock(pid):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    quantity = data.get("quantity")

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify(error="Quantité invalide"), 400

    with db() as conn:
        cursor = conn.execute("""
            UPDATE products
            SET stock = stock + ?
            WHERE id = ?
        """, (quantity, pid))

        if cursor.rowcount == 0:
            return jsonify(error="Produit introuvable"), 404

    return jsonify(message="Stock restauré")


init()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
