import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql://pme:pme_password@localhost:5432/notifications_test"
)

import pytest

import app as notif_app


@pytest.fixture()
def client():
    with notif_app.db() as cur:
        cur.execute("DROP TABLE IF EXISTS notifications")
    notif_app.init()
    notif_app.app.config["TESTING"] = True
    return notif_app.app.test_client()
