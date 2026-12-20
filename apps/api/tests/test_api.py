import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import CustomerCreate, ProductCreate, app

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


def test_customer_payload_rejects_empty_code():
    with pytest.raises(ValidationError):
        CustomerCreate.model_validate({"customer_code": "", "full_name": "Test Customer"})



def test_product_payload_rejects_empty_sku():
    with pytest.raises(ValidationError):
        ProductCreate.model_validate({"sku": "", "name": "Test Product"})


def test_product_payload_rejects_whitespace_only_fields():
    with pytest.raises(ValidationError):
        ProductCreate.model_validate({"sku": "   ", "name": "Test Product"})
    with pytest.raises(ValidationError):
        ProductCreate.model_validate({"sku": "SKU-001", "name": " \t "})


def test_product_catalog_requires_authentication():
    response = client.get("/api/v1/products")
    assert response.status_code == 401


def test_product_creation_requires_authentication():
    response = client.post(
        "/api/v1/products",
        json={"sku": "SKU-001", "name": "Demo Product"},
    )
    assert response.status_code == 401



def test_sales_listing_requires_authentication():
    response = client.get("/api/v1/sales")
    assert response.status_code == 401



def test_organization_discovery_requires_authentication():
    response = client.get("/api/v1/organizations")
    assert response.status_code == 401
