import os
import sqlite3
import requests

from flask import Flask, jsonify, request

app = Flask(__name__)

DB = os.getenv("DB_PATH", "/data/commandes.db")

CATALOGUE_URL = os.getenv(
    "CATALOGUE_URL",
    "http://catalogue:5001"
)

NOTIFY_URL = os.getenv(
    "NOTIFY_URL",
    "http://notifications:5003"
)


def db():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    os.makedirs(os.path.dirname(DB), exist_ok=True)

    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                total REAL NOT NULL,
                email TEXT NOT NULL
            )
        """)


@app.get("/health")
def health():
    return jsonify(status="ok", service="commandes")


@app.get("/orders")
def list_orders():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.post("/orders")
def create_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(error="JSON invalide"), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity")
    email = data.get("email")

    if isinstance(product_id, bool) or not isinstance(product_id, int) or product_id <= 0:
        return jsonify(error="Identifiant du produit invalide"), 400

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify(error="Quantité invalide"), 400

    if not isinstance(email, str) or "@" not in email or "." not in email:
        return jsonify(error="Adresse email invalide"), 400

    # 1. Vérifier le produit dans le Catalogue

    try:
        response = requests.get(
            f"{CATALOGUE_URL}/products/{product_id}",
            timeout=5
        )

        if response.status_code == 404:
            return jsonify(error="Produit introuvable"), 404

        response.raise_for_status()

        product = response.json()

    except requests.exceptions.RequestException:
        return jsonify(
            error="Impossible de contacter le service Catalogue"
        ), 503

    # 2. Vérifier le stock

    if product["stock"] < quantity:
        return jsonify(error="Stock insuffisant"), 400

    total = product["price"] * quantity

    # 3. Réserver le stock

    try:
        reservation = requests.post(
            f"{CATALOGUE_URL}/products/{product_id}/reserve",
            json={"quantity": quantity},
            timeout=5
        )

        if reservation.status_code == 400:
            return jsonify(error="Stock insuffisant"), 400

        if reservation.status_code == 404:
            return jsonify(error="Produit introuvable"), 404

        reservation.raise_for_status()

    except requests.exceptions.RequestException:
        return jsonify(
            error="Impossible de réserver le stock"
        ), 503

    # 4. Enregistrer la commande

    try:
        with db() as conn:
            cursor = conn.execute("""
                INSERT INTO orders(product_id, quantity, total, email)
                VALUES (?, ?, ?, ?)
            """, (product_id, quantity, total, email))

            order_id = cursor.lastrowid

    except sqlite3.Error:

        # Restaurer le stock si l'enregistrement échoue

        try:
            requests.post(
                f"{CATALOGUE_URL}/products/{product_id}/release",
                json={"quantity": quantity},
                timeout=5
            )
        except requests.exceptions.RequestException:
            app.logger.exception("Impossible de restaurer le stock")

        return jsonify(error="Erreur lors de l'enregistrement"), 500

    # 5. Envoyer la notification

    notification_status = "envoyée"

    try:
        notification = requests.post(
            f"{NOTIFY_URL}/notify",
            json={
                "email": email,
                "message": f"Votre commande n°{order_id} est confirmée. Total : {total} TND"
            },
            timeout=5
        )

        notification.raise_for_status()

    except requests.exceptions.RequestException:
        notification_status = "échec de l'envoi"
        app.logger.exception("Erreur lors de l'envoi de la notification")

    return jsonify(
        message="Commande enregistrée avec succès",
        order_id=order_id,
        total=total,
        notification=notification_status
    ), 201


init()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
