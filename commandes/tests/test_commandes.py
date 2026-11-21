import requests

import app as commandes_app

ORDER = {"product_id": 1, "quantity": 2, "email": "client@test.tn"}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["service"] == "commandes"


def test_create_order_success(client, fake_services):
    r = client.post("/orders", json=ORDER)
    assert r.status_code == 201
    body = r.get_json()
    assert body["total"] == 17.0
    assert body["notification"] == "envoyée"

    orders = client.get("/orders").get_json()
    assert len(orders) == 1
    assert orders[0]["email"] == "client@test.tn"

    urls = [c[1] for c in fake_services["calls"]]
    assert any(u.endswith("/products/1/reserve") for u in urls)
    assert any(u.endswith("/notify") for u in urls)


def test_create_order_invalid_inputs(client, fake_services):
    assert client.post("/orders", json={**ORDER, "quantity": 0}).status_code == 400
    assert client.post("/orders", json={**ORDER, "product_id": "1"}).status_code == 400
    assert client.post("/orders", json={**ORDER, "email": "pas-un-email"}).status_code == 400
    assert client.post("/orders", data="pas du json").status_code == 400


def test_create_order_unknown_product(client, fake_services):
    r = client.post("/orders", json={**ORDER, "product_id": 999})
    assert r.status_code == 404
    assert client.get("/orders").get_json() == []


def test_create_order_insufficient_stock(client, fake_services):
    r = client.post("/orders", json={**ORDER, "quantity": 1000})
    assert r.status_code == 400
    assert client.get("/orders").get_json() == []


def test_catalogue_unavailable_returns_503(client, monkeypatch):
    def boom(*args, **kwargs):
        raise requests.exceptions.ConnectionError("catalogue hors service")

    monkeypatch.setattr(commandes_app.requests, "get", boom)
    assert client.post("/orders", json=ORDER).status_code == 503


def test_notification_failure_does_not_cancel_order(client, fake_services, monkeypatch):
    original_post = commandes_app.requests.post

    def post_with_failing_notify(url, **kwargs):
        if url.endswith("/notify"):
            raise requests.exceptions.ConnectionError("notifications hors service")
        return original_post(url, **kwargs)

    monkeypatch.setattr(commandes_app.requests, "post", post_with_failing_notify)
    r = client.post("/orders", json=ORDER)
    assert r.status_code == 201
    assert r.get_json()["notification"] == "échec de l'envoi"
    assert len(client.get("/orders").get_json()) == 1


# ---------------------------------------------------------------
# Sécurité
# ---------------------------------------------------------------
def test_list_orders_requires_admin_key(anon_client):
    assert anon_client.get("/orders").status_code == 401


def test_list_orders_rejects_wrong_key(anon_client):
    assert anon_client.get("/orders", headers={"X-API-Key": "faux"}).status_code == 401


def test_customers_can_still_create_orders_without_secret(anon_client, fake_services):
    # Passer commande reste public : seule la consultation est protégée
    r = anon_client.post("/orders", json=ORDER)
    assert r.status_code == 201


def test_internal_token_is_sent_to_other_services(client, fake_services):
    client.post("/orders", json=ORDER)
    reserve = next(h for u, h in fake_services["headers"] if u.endswith("/reserve"))
    notify = next(h for u, h in fake_services["headers"] if u.endswith("/notify"))
    assert reserve.get("X-Internal-Token") == "test-internal-token"
    assert notify.get("X-Internal-Token") == "test-internal-token"
