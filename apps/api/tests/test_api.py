from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_liveness_is_public():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_platform_metadata_is_public():
    response = client.get("/api/v1/platform")
    assert response.status_code == 200
    body = response.json()
    assert body["product"] == "JAI"
    assert body["database"] == "postgresql"
    assert body["vector_store"] == "pgvector"


def test_protected_profile_requires_bearer_token():
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_customer_payload_validation_rejects_empty_code():
    response = client.post(
        "/api/v1/customers",
        json={"customer_code": "", "full_name": "Test Customer"},
    )
    assert response.status_code == 422
