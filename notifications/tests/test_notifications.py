def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["service"] == "notifications"


def test_notify_success_and_list(client):
    r = client.post("/notify", json={"email": "client@test.tn", "message": "Commande confirmée"})
    assert r.status_code == 201
    assert r.get_json()["status"] == "envoyée"

    items = client.get("/notifications").get_json()
    assert len(items) == 1
    assert items[0]["email"] == "client@test.tn"
    assert items[0]["message"] == "Commande confirmée"


def test_notify_invalid_email(client):
    assert client.post("/notify", json={"email": "invalide", "message": "x"}).status_code == 400


def test_notify_missing_message(client):
    assert client.post("/notify", json={"email": "a@b.tn", "message": "  "}).status_code == 400


def test_notify_invalid_json(client):
    assert client.post("/notify", data="pas du json").status_code == 400


def test_list_is_most_recent_first(client):
    client.post("/notify", json={"email": "a@b.tn", "message": "premier"})
    client.post("/notify", json={"email": "a@b.tn", "message": "second"})
    items = client.get("/notifications").get_json()
    assert [i["message"] for i in items] == ["second", "premier"]


# ---------------------------------------------------------------
# Sécurité : routes protégées par secret
# ---------------------------------------------------------------
def test_notify_requires_internal_token(anon_client):
    r = anon_client.post("/notify", json={"email": "a@b.tn", "message": "Bonjour"})
    assert r.status_code == 401


def test_notify_rejects_wrong_token(anon_client):
    r = anon_client.post(
        "/notify",
        json={"email": "a@b.tn", "message": "Bonjour"},
        headers={"X-Internal-Token": "faux"},
    )
    assert r.status_code == 401


def test_list_notifications_requires_admin_key(anon_client, client):
    client.post("/notify", json={"email": "a@b.tn", "message": "Bonjour"})
    assert anon_client.get("/notifications").status_code == 401
    assert client.get("/notifications").status_code == 200


def test_health_stays_public(anon_client):
    assert anon_client.get("/health").status_code == 200
