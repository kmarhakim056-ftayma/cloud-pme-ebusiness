import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql://pme:pme_password@localhost:5432/commandes_test"
)


# Secrets de test (doivent être définis AVANT l'import de l'application)
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("INTERNAL_TOKEN", "test-internal-token")

import pytest
import requests

import app as commandes_app


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"HTTP {self.status_code}")


@pytest.fixture()
def client():
    with commandes_app.db() as cur:
        cur.execute("DROP TABLE IF EXISTS orders")
    commandes_app.init()
    commandes_app.app.config["TESTING"] = True
    test_client = commandes_app.app.test_client()
    # Client « administrateur » : peut consulter la liste des commandes
    test_client.environ_base.update({"HTTP_X_API_KEY": "test-admin-key"})
    return test_client


@pytest.fixture()
def anon_client(client):
    """Client SANS aucun secret (visiteur anonyme)."""
    return commandes_app.app.test_client()


@pytest.fixture()
def fake_services(monkeypatch):
    """Simule les services Catalogue et Notifications (aucun appel réseau réel)."""
    state = {"calls": [], "headers": []}
    product = {"id": 1, "name": "Savon à l'huile d'olive", "price": 8.5, "stock": 100}

    def fake_get(url, **kwargs):
        state["calls"].append(("GET", url))
        if url.endswith("/products/1"):
            return FakeResponse(200, product)
        return FakeResponse(404, {"error": "Produit introuvable"})

    def fake_post(url, **kwargs):
        state["calls"].append(("POST", url, kwargs.get("json")))
        state["headers"].append((url, kwargs.get("headers") or {}))
        if "/reserve" in url:
            return FakeResponse(200, {"message": "ok"})
        if "/release" in url:
            return FakeResponse(200, {"message": "ok"})
        if url.endswith("/notify"):
            return FakeResponse(201, {"status": "envoyée"})
        return FakeResponse(404)

    monkeypatch.setattr(commandes_app.requests, "get", fake_get)
    monkeypatch.setattr(commandes_app.requests, "post", fake_post)
    state["product"] = product
    return state
