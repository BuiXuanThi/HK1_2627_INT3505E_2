import pytest
from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c

def test_healthz_returns_200(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"

def test_index_returns_service_name(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.get_json()["service"] == "btvn1-api"
