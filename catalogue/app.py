import hmac
import os
import time
from contextlib import contextmanager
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
    "postgresql://pme:pme_password@catalogue-db:5432/catalogue"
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
    """Crée la table et les produits de démonstration (avec attente de la base)."""
    for attempt in range(1, retries + 1):
        try:
            with db() as cur:
                # Verrou : évite les doublons si plusieurs workers démarrent ensemble
                cur.execute("SELECT pg_advisory_xact_lock(1001)")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS products (
                        id SERIAL PRIMARY KEY,
                        name TEXT NOT NULL,
                        price DOUBLE PRECISION NOT NULL CHECK (price > 0),
                        stock INTEGER NOT NULL CHECK (stock >= 0)
                    )
                """)
                cur.execute("SELECT COUNT(*) AS n FROM products")
                if cur.fetchone()["n"] == 0:
                    cur.executemany(
                        "INSERT INTO products(name, price, stock) VALUES (%s, %s, %s)",
                        [
                            ("Savon à l'huile d'olive", 8.5, 100),
                            ("Huile essentielle de lavande", 25.0, 50),
                            ("Crème au beurre de karité", 18.0, 70),
                        ],
                    )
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
        return jsonify(status="error", service="catalogue", database="indisponible"), 503
    return jsonify(status="ok", service="catalogue", database="postgresql")


@app.get("/products")
def list_products():
    with db() as cur:
        cur.execute("SELECT * FROM products ORDER BY id")
        rows = cur.fetchall()
    return jsonify(rows)


@app.get("/products/<int:pid>")
def get_product(pid):
    with db() as cur:
        cur.execute("SELECT * FROM products WHERE id = %s", (pid,))
        row = cur.fetchone()

    if not row:
        return jsonify(error="Produit introuvable"), 404

    return jsonify(row)


@app.post("/products")
@require_secret(ADMIN_API_KEY, "X-API-Key")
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

    with db() as cur:
        cur.execute(
            "INSERT INTO products(name, price, stock) VALUES (%s, %s, %s) RETURNING id",
            (name.strip(), price, stock),
        )
        product_id = cur.fetchone()["id"]

    return jsonify(message="Produit ajouté avec succès", id=product_id), 201


@app.post("/products/<int:pid>/reserve")
@require_secret(INTERNAL_TOKEN, "X-Internal-Token")
def reserve_stock(pid):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    quantity = data.get("quantity")

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify(error="Quantité invalide"), 400

    with db() as cur:
        # Décrément atomique : impossible de passer sous zéro, même en concurrence
        cur.execute(
            """
            UPDATE products SET stock = stock - %s
            WHERE id = %s AND stock >= %s
            RETURNING stock
            """,
            (quantity, pid, quantity),
        )
        updated = cur.fetchone()

        if updated:
            return jsonify(
                message="Stock réservé avec succès",
                remaining_stock=updated["stock"]
            )

        cur.execute("SELECT 1 FROM products WHERE id = %s", (pid,))
        exists = cur.fetchone()

    if not exists:
        return jsonify(error="Produit introuvable"), 404

    return jsonify(error="Stock insuffisant"), 400


@app.post("/products/<int:pid>/release")
@require_secret(INTERNAL_TOKEN, "X-Internal-Token")
def release_stock(pid):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    quantity = data.get("quantity")

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify(error="Quantité invalide"), 400

    with db() as cur:
        cur.execute(
            "UPDATE products SET stock = stock + %s WHERE id = %s",
            (quantity, pid),
        )
        found = cur.rowcount

    if found == 0:
        return jsonify(error="Produit introuvable"), 404

    return jsonify(message="Stock restauré")


init()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
