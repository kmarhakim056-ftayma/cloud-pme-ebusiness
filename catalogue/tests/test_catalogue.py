def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["service"] == "catalogue"


def test_list_products_contains_seed_data(client):
    r = client.get("/products")
    assert r.status_code == 200
    products = r.get_json()
    assert len(products) == 3
    assert products[0]["name"] == "Savon à l'huile d'olive"
    assert products[0]["price"] == 8.5


def test_get_product_found(client):
    r = client.get("/products/1")
    assert r.status_code == 200
    assert r.get_json()["stock"] == 100


def test_get_product_not_found(client):
    assert client.get("/products/999").status_code == 404


def test_add_product_valid(client):
    r = client.post("/products", json={"name": "Savon au miel", "price": 9.0, "stock": 20})
    assert r.status_code == 201
    new_id = r.get_json()["id"]
    assert client.get(f"/products/{new_id}").get_json()["name"] == "Savon au miel"


def test_add_product_invalid(client):
    assert client.post("/products", json={"name": "", "price": 5}).status_code == 400
    assert client.post("/products", json={"name": "X", "price": -1}).status_code == 400
    assert client.post("/products", json={"name": "X", "price": 5, "stock": -3}).status_code == 400
    assert client.post("/products", data="pas du json").status_code == 400


def test_reserve_stock_success(client):
    r = client.post("/products/1/reserve", json={"quantity": 10})
    assert r.status_code == 200
    assert r.get_json()["remaining_stock"] == 90
    assert client.get("/products/1").get_json()["stock"] == 90


def test_reserve_stock_insufficient(client):
    r = client.post("/products/1/reserve", json={"quantity": 101})
    assert r.status_code == 400
    assert client.get("/products/1").get_json()["stock"] == 100


def test_reserve_stock_unknown_product(client):
    assert client.post("/products/999/reserve", json={"quantity": 1}).status_code == 404


def test_reserve_stock_invalid_quantity(client):
    assert client.post("/products/1/reserve", json={"quantity": 0}).status_code == 400
    assert client.post("/products/1/reserve", json={"quantity": "2"}).status_code == 400


def test_release_stock(client):
    client.post("/products/1/reserve", json={"quantity": 5})
    r = client.post("/products/1/release", json={"quantity": 5})
    assert r.status_code == 200
    assert client.get("/products/1").get_json()["stock"] == 100


def test_release_unknown_product(client):
    assert client.post("/products/999/release", json={"quantity": 1}).status_code == 404


# ---------------------------------------------------------------
# Sécurité : routes protégées par secret
# ---------------------------------------------------------------
def test_add_product_requires_api_key(anon_client):
    r = anon_client.post("/products", json={"name": "X", "price": 5, "stock": 1})
    assert r.status_code == 401


def test_add_product_rejects_wrong_api_key(anon_client):
    r = anon_client.post(
        "/products",
        json={"name": "X", "price": 5, "stock": 1},
        headers={"X-API-Key": "mauvaise-cle"},
    )
    assert r.status_code == 401


def test_reserve_and_release_require_internal_token(anon_client, client):
    assert anon_client.post("/products/1/reserve", json={"quantity": 1}).status_code == 401
    assert anon_client.post("/products/1/release", json={"quantity": 1}).status_code == 401
    # Le stock n'a pas bougé
    assert client.get("/products/1").get_json()["stock"] == 100


def test_admin_key_cannot_replace_internal_token(anon_client):
    r = anon_client.post(
        "/products/1/reserve",
        json={"quantity": 1},
        headers={"X-API-Key": "test-admin-key"},
    )
    assert r.status_code == 401


def test_public_reads_stay_open(anon_client):
    assert anon_client.get("/products").status_code == 200
    assert anon_client.get("/products/1").status_code == 200
    assert anon_client.get("/health").status_code == 200
