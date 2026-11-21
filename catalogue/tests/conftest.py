import os

# Base de données de test (en CI : service PostgreSQL de GitHub Actions)
os.environ.setdefault(
    "DATABASE_URL", "postgresql://pme:pme_password@localhost:5432/catalogue_test"
)


# Secrets de test (doivent être définis AVANT l'import de l'application)
os.environ.setdefault("ADMIN_API_KEY", "test-admin-key")
os.environ.setdefault("INTERNAL_TOKEN", "test-internal-token")

import pytest

import app as catalogue_app


@pytest.fixture()
def client():
    """Client de test avec une table 'products' remise à zéro (3 produits de démo)."""
    with catalogue_app.db() as cur:
        cur.execute("DROP TABLE IF EXISTS products")
    catalogue_app.init()
    catalogue_app.app.config["TESTING"] = True
    test_client = catalogue_app.app.test_client()
    # Client « autorisé » : envoie la clé admin et le jeton interne
    test_client.environ_base.update({
        "HTTP_X_API_KEY": "test-admin-key",
        "HTTP_X_INTERNAL_TOKEN": "test-internal-token",
    })
    return test_client


@pytest.fixture()
def anon_client(client):
    """Client SANS aucun secret (visiteur anonyme)."""
    return catalogue_app.app.test_client()
