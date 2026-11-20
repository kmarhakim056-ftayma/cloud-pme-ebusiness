import os
import time
from contextlib import contextmanager

import psycopg2
import psycopg2.extras
import requests

from flask import Flask, jsonify, request

app = Flask(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://pme:pme_password@commandes-db:5432/commandes"
)

CATALOGUE_URL = os.getenv(
    "CATALOGUE_URL",
    "http://catalogue:5001"
)

NOTIFY_URL = os.getenv(
    "NOTIFY_URL",
    "http://notifications:5003"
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
                cur.execute("SELECT pg_advisory_xact_lock(1002)")
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS orders (
                        id SERIAL PRIMARY KEY,
                        product_id INTEGER NOT NULL,
                        quantity INTEGER NOT NULL CHECK (quantity > 0),
                        total DOUBLE PRECISION NOT NULL,
                        email TEXT NOT NULL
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
        return jsonify(status="error", service="commandes", database="indisponible"), 503
    return jsonify(status="ok", service="commandes", database="postgresql")


@app.get("/orders")
def list_orders():
    with db() as cur:
        cur.execute("SELECT * FROM orders ORDER BY id DESC")
        rows = cur.fetchall()

    return jsonify(rows)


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
        with db() as cur:
            cur.execute("""
                INSERT INTO orders(product_id, quantity, total, email)
                VALUES (%s, %s, %s, %s) RETURNING id
            """, (product_id, quantity, total, email))

            order_id = cur.fetchone()["id"]

    except psycopg2.Error:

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
