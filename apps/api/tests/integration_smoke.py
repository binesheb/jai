import os
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from main import ai_db_connect, app


@pytest.mark.skipif(
    os.getenv("JAI_RUN_DB_INTEGRATION") != "1",
    reason="Set JAI_RUN_DB_INTEGRATION=1 in the deployed API container",
)
def test_complete_tenant_scoped_business_flow():
    bootstrap_token = os.environ["JAI_BOOTSTRAP_TOKEN"]
    admin_email = "admin@integration.example.com"
    admin_password = "CI-Integration-Password-123!"

    with TestClient(app) as client:
        bootstrap = client.post(
            "/api/v1/setup/bootstrap",
            json={
                "bootstrap_token": bootstrap_token,
                "organization_name": "JAI Integration One",
                "organization_slug": "jai-integration-one",
                "admin_name": "Integration Administrator",
                "admin_email": admin_email,
                "admin_password": admin_password,
                "first_location_name": "Main Location",
                "first_location_code": "MAIN",
            },
        )
        assert bootstrap.status_code == 201, bootstrap.text
        org_one = bootstrap.json()["organization_id"]

        login = client.post(
            "/api/v1/auth/token",
            data={"username": admin_email, "password": admin_password},
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        auth = {"Authorization": f"Bearer {token}"}

        def tenant_headers(organization_id: str) -> dict[str, str]:
            return {**auth, "X-Organization-ID": organization_id}

        org_one_headers = tenant_headers(org_one)

        ai_status = client.get("/api/v1/ai/status", headers=org_one_headers)
        assert ai_status.status_code == 200
        assert ai_status.json()["runtime_available"] is False
        knowledge_list = client.get("/api/v1/knowledge/documents", headers=org_one_headers)
        assert knowledge_list.status_code == 200
        assert knowledge_list.json()["items"] == []
        chat_not_configured = client.post(
            "/api/v1/ai/chat",
            headers=org_one_headers,
            json={"question": "Summarize our sales performance", "history": []},
        )
        assert chat_not_configured.status_code == 503

        org_one_locations = client.get("/api/v1/locations", headers=org_one_headers)
        assert org_one_locations.status_code == 200
        location_one = org_one_locations.json()[0]["id"]

        customer_one_response = client.post(
            "/api/v1/customers",
            headers=org_one_headers,
            json={"customer_code": "C-ONE", "full_name": "Tenant One Customer"},
        )
        assert customer_one_response.status_code == 201, customer_one_response.text
        customer_one = customer_one_response.json()["id"]

        staff_password = "CI-Staff-Password-123!"
        staff_user = client.post(
            "/api/v1/users",
            headers=org_one_headers,
            json={
                "email": "staff@integration.example.com",
                "display_name": "Integration Staff",
                "password": staff_password,
                "role": "staff",
            },
        )
        assert staff_user.status_code == 201, staff_user.text
        staff_login = client.post(
            "/api/v1/auth/token",
            data={"username": "staff@integration.example.com", "password": staff_password},
        )
        assert staff_login.status_code == 200, staff_login.text
        staff_headers = {
            "Authorization": f"Bearer {staff_login.json()['access_token']}",
            "X-Organization-ID": org_one,
        }
        denied_product = client.post(
            "/api/v1/products",
            headers=staff_headers,
            json={"sku": "STAFF-FORBIDDEN", "name": "Must Not Be Created"},
        )
        assert denied_product.status_code == 403

        product_one_response = client.post(
            "/api/v1/products",
            headers=org_one_headers,
            json={"sku": "SKU-ONE", "name": "Tenant One Product"},
        )
        assert product_one_response.status_code == 201, product_one_response.text
        product_one = product_one_response.json()["id"]

        sale_one_response = client.post(
            "/api/v1/sales",
            headers=org_one_headers,
            json={
                "external_sale_id": "SALE-ONE",
                "location_id": location_one,
                "customer_id": customer_one,
                "sale_at": datetime.now(timezone.utc).isoformat(),
                "currency": "INR",
                "items": [{
                    "product_id": product_one,
                    "quantity": 1,
                    "unit_price": 1000,
                    "discount_amount": 0,
                }],
            },
        )
        assert sale_one_response.status_code == 201, sale_one_response.text
        assert sale_one_response.json()["loyalty_points_earned"] == 10

        loyalty_one = client.get(
            f"/api/v1/customers/{customer_one}/loyalty",
            headers=org_one_headers,
        )
        assert loyalty_one.status_code == 200, loyalty_one.text
        assert loyalty_one.json()["points_balance"] == 10

        foreign_currency_sale = client.post(
            "/api/v1/sales",
            headers=org_one_headers,
            json={
                "external_sale_id": "SALE-ONE-USD",
                "location_id": location_one,
                "customer_id": customer_one,
                "sale_at": datetime.now(timezone.utc).isoformat(),
                "currency": "USD",
                "items": [{
                    "product_id": product_one,
                    "quantity": 1,
                    "unit_price": 50,
                    "discount_amount": 0,
                }],
            },
        )
        assert foreign_currency_sale.status_code == 201, foreign_currency_sale.text

        org_two_response = client.post(
            "/api/v1/organizations",
            headers=auth,
            json={"name": "JAI Integration Two", "slug": "jai-integration-two"},
        )
        assert org_two_response.status_code == 201, org_two_response.text
        org_two = org_two_response.json()["id"]
        org_two_headers = tenant_headers(org_two)

        location_two_response = client.post(
            "/api/v1/locations",
            headers=org_two_headers,
            json={"name": "Second Location", "code": "SECOND"},
        )
        assert location_two_response.status_code == 201, location_two_response.text
        location_two = location_two_response.json()["id"]

        customer_two_response = client.post(
            "/api/v1/customers",
            headers=org_two_headers,
            json={"customer_code": "C-TWO", "full_name": "Tenant Two Customer"},
        )
        assert customer_two_response.status_code == 201, customer_two_response.text
        customer_two = customer_two_response.json()["id"]

        product_two_response = client.post(
            "/api/v1/products",
            headers=org_two_headers,
            json={"sku": "SKU-TWO", "name": "Tenant Two Product"},
        )
        assert product_two_response.status_code == 201, product_two_response.text
        product_two = product_two_response.json()["id"]

        sale_two_response = client.post(
            "/api/v1/sales",
            headers=org_two_headers,
            json={
                "external_sale_id": "SALE-TWO",
                "location_id": location_two,
                "customer_id": customer_two,
                "sale_at": datetime.now(timezone.utc).isoformat(),
                "currency": "INR",
                "items": [{
                    "product_id": product_two,
                    "quantity": 1,
                    "unit_price": 500,
                    "discount_amount": 0,
                }],
            },
        )
        assert sale_two_response.status_code == 201, sale_two_response.text

        customers_one = client.get("/api/v1/customers", headers=org_one_headers).json()
        customers_two = client.get("/api/v1/customers", headers=org_two_headers).json()
        assert [item["id"] for item in customers_one["items"]] == [customer_one]
        assert [item["id"] for item in customers_two["items"]] == [customer_two]

        products_one = client.get("/api/v1/products", headers=org_one_headers).json()
        products_two = client.get("/api/v1/products", headers=org_two_headers).json()
        assert [item["sku"] for item in products_one["items"]] == ["SKU-ONE"]
        assert [item["sku"] for item in products_two["items"]] == ["SKU-TWO"]

        sales_one = client.get("/api/v1/sales", headers=org_one_headers).json()
        sales_two = client.get("/api/v1/sales", headers=org_two_headers).json()
        assert {item["external_sale_id"] for item in sales_one["items"]} == {"SALE-ONE", "SALE-ONE-USD"}
        assert [item["external_sale_id"] for item in sales_two["items"]] == ["SALE-TWO"]

        # The AI connection can read tenant-scoped business facts, but its
        # database role has no access to other tenants or identity tables.
        with ai_db_connect(org_one) as ai_conn:
            assert ai_conn.execute("SELECT count(id) FROM sales").fetchone()[0] == 2
            assert ai_conn.execute("SELECT count(id) FROM customers").fetchone()[0] == 1
            ai_conn.execute(
                """INSERT INTO audit_events (organization_id, action, resource_type, outcome)
                   VALUES (%s, 'test.ai.readonly', 'integration', 'success')""",
                (org_one,),
            )

        hidden_loyalty = client.get(
            f"/api/v1/customers/{customer_two}/loyalty",
            headers=org_one_headers,
        )
        assert hidden_loyalty.status_code == 404

        overview_one = client.get("/api/v1/analytics/overview", headers=org_one_headers).json()
        overview_two = client.get("/api/v1/analytics/overview", headers=org_two_headers).json()
        assert overview_one["sales_count"] == 2
        assert overview_one["customer_count"] == 1
        assert {
            item["currency"]: item["sales_count"]
            for item in overview_one["sales_by_currency"]
        } == {"INR": 1, "USD": 1}
        assert {
            item["currency"]: item["sales_count"]
            for item in overview_two["sales_by_currency"]
        } == {"INR": 1}
        assert overview_two["sales_count"] == 1
        assert overview_two["customer_count"] == 1
