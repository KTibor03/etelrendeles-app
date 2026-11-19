import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.testing = True
    return app.test_client()


ORDER = {
    "customer": "Teszt Elek",
    "address": "2143 Kistarcsa, Fő út 1.",
    "items": [{"item_id": 3, "qty": 2}],
    "coupon": "ELSO20",
}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_index_page_lists_menu(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "Margherita pizza" in r.get_data(as_text=True)


def test_menu(client):
    r = client.get("/api/menu")
    assert r.status_code == 200
    assert len(r.get_json()) >= 5


def test_quote_does_not_store(client):
    r = client.post("/api/quote", json={"items": [{"item_id": 1, "qty": 1}]})
    assert r.status_code == 200
    assert r.get_json()["total"] == 2890 + 590
    assert client.get("/api/orders").get_json() == []


def test_create_and_get_order(client):
    r = client.post("/api/orders", json=ORDER)
    assert r.status_code == 201
    body = r.get_json()
    assert body["subtotal"] == 6980
    assert body["discount"] == 1396
    assert body["delivery_fee"] == 0
    assert body["total"] == 5584
    r2 = client.get(f"/api/orders/{body['id']}")
    assert r2.status_code == 200
    assert r2.get_json()["customer"] == "Teszt Elek"


def test_create_order_validation_error(client):
    r = client.post("/api/orders", json={**ORDER, "items": [{"item_id": 42, "qty": 1}]})
    assert r.status_code == 400
    assert "error" in r.get_json()


def test_create_order_requires_json(client):
    r = client.post("/api/orders", data="nem json", content_type="text/plain")
    assert r.status_code == 400


def test_unknown_order_404(client):
    assert client.get("/api/orders/9999").status_code == 404
    assert client.patch("/api/orders/9999/status", json={"status": "készül"}).status_code == 404


def test_status_update_and_conflict(client):
    oid = client.post("/api/orders", json=ORDER).get_json()["id"]
    r = client.patch(f"/api/orders/{oid}/status", json={"status": "készül"})
    assert r.status_code == 200 and r.get_json()["status"] == "készül"
    r = client.patch(f"/api/orders/{oid}/status", json={"status": "kiszállítva"})
    assert r.status_code == 409


def test_quote_invalid_coupon_400(client):
    r = client.post("/api/quote", json={"items": [{"item_id": 1, "qty": 1}], "coupon": "NINCS"})
    assert r.status_code == 400
