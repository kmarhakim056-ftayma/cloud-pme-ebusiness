import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql://pme:pme_password@localhost:5432/notifications_test"
)


# Secrets de test (doivent être définis AVANT l'import de l'application)
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("INTERNAL_TOKEN", "test-internal-token")

import pytest

import app as notif_app


@pytest.fixture()
def client():
    with notif_app.db() as cur:
        cur.execute("DROP TABLE IF EXISTS notifications")
    notif_app.init()
    notif_app.app.config["TESTING"] = True
    test_client = notif_app.app.test_client()
    # Client « autorisé » : envoie la clé admin et le jeton interne
    test_client.environ_base.update({
        "HTTP_X_API_KEY": "test-admin-key",
        "HTTP_X_INTERNAL_TOKEN": "test-internal-token",
    })
    return test_client


@pytest.fixture()
def anon_client(client):
    """Client SANS aucun secret (visiteur anonyme)."""
    return notif_app.app.test_client()
