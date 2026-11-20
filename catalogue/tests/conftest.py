import os

# Base de données de test (en CI : service PostgreSQL de GitHub Actions)
os.environ.setdefault(
    "DATABASE_URL", "postgresql://pme:pme_password@localhost:5432/catalogue_test"
)

import pytest

import app as catalogue_app


@pytest.fixture()
def client():
    """Client de test avec une table 'products' remise à zéro (3 produits de démo)."""
    with catalogue_app.db() as cur:
        cur.execute("DROP TABLE IF EXISTS products")
    catalogue_app.init()
    catalogue_app.app.config["TESTING"] = True
    return catalogue_app.app.test_client()
