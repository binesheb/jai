from __future__ import annotations

import os
from decimal import Decimal, ROUND_DOWN
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID

import jwt
import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field

from ai_service import AIServiceError, get_runtime_status, prepare_document, run_chat, store_document

APP_VERSION = os.getenv("JAI_VERSION", "0.1.0")
DB_HOST = os.getenv("JAI_DB_HOST", "postgres")
DB_PORT = int(os.getenv("JAI_DB_PORT", "5432"))
DB_NAME = os.getenv("JAI_POSTGRES_DB", "jai")
DB_USER = os.getenv("JAI_DB_USER", "jai_app")
DB_PASSWORD = os.getenv("JAI_DB_PASSWORD", "")
AI_DB_USER = os.getenv("JAI_AI_DB_USER", "jai_ai")
AI_DB_PASSWORD = os.getenv("JAI_AI_DB_PASSWORD", "")
JWT_SECRET = os.getenv("JAI_JWT_SECRET", "")
BOOTSTRAP_TOKEN = os.getenv("JAI_BOOTSTRAP_TOKEN", "")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("JAI_ACCESS_TOKEN_MINUTES", "30"))

app = FastAPI(
    title="JAI Business Platform API",
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)
@app.exception_handler(psycopg.errors.UniqueViolation)
async def unique_conflict_handler(request, exc):
    return JSONResponse(
        status_code=409,
        content={"detail": "A record with the same unique identifier already exists"},
    )


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")
password_hash = PasswordHash.recommended()


def db_connect(organization_id: UUID | str | None = None):
    if not DB_PASSWORD:
        raise HTTPException(status_code=503, detail="Database credentials are not configured")
    conn = psycopg.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASSWORD, connect_timeout=5,
    )
    if organization_id is not None:
        # SET LOCAL is transaction-scoped and is cleared automatically when the
        # connection context commits or rolls back.
        conn.execute(
            "SELECT set_config('jai.organization_id', %s, true)",
            (str(organization_id),),
        )
    return conn


def ai_db_connect(organization_id: UUID | str | None = None):
    """Open an RLS-scoped connection using the dedicated read-only AI role."""
    if not AI_DB_PASSWORD or AI_DB_USER == DB_USER:
        raise HTTPException(status_code=503, detail="Dedicated AI database credentials are not configured")
    conn = psycopg.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=AI_DB_USER, password=AI_DB_PASSWORD, connect_timeout=5,
    )
    if organization_id is not None:
        conn.execute(
            "SELECT set_config('jai.organization_id', %s, true)",
            (str(organization_id),),
        )
    return conn



def require_runtime_secrets() -> None:
    if len(JWT_SECRET) < 32:
        raise HTTPException(status_code=503, detail="JAI_JWT_SECRET must contain at least 32 characters")


class BootstrapRequest(BaseModel):
    bootstrap_token: str = Field(min_length=24, max_length=256)
    organization_name: str = Field(min_length=2, max_length=160)
    organization_slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    admin_name: str = Field(min_length=2, max_length=120)
    admin_email: EmailStr
    admin_password: str = Field(min_length=12, max_length=256)
    first_location_name: str = Field(min_length=2, max_length=120)
    first_location_code: str = Field(min_length=2, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")


class CustomerCreate(BaseModel):
    customer_code: str = Field(min_length=1, max_length=64)
    full_name: str = Field(min_length=1, max_length=160)
    mobile: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=100)
    marketing_consent: bool = False


class LocationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    code: str = Field(min_length=2, max_length=24, pattern=r"^[A-Za-z0-9_-]+$")


def create_access_token(user_id: UUID) -> str:
    require_runtime_secrets()
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    require_runtime_secrets()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token",
                            headers={"WWW-Authenticate": "Bearer"})
    with db_connect() as conn:
        row = conn.execute(
            "SELECT id, email, display_name, is_superadmin FROM users WHERE id = %s AND is_active = TRUE",
            (user_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="User is inactive or does not exist")
    return {"id": row[0], "email": row[1], "display_name": row[2], "is_superadmin": row[3]}


def get_tenant_context(
    user: Annotated[dict, Depends(get_current_user)],
    organization_id: Annotated[str | None, Header(alias="X-Organization-ID")] = None,
) -> dict:
    with db_connect() as conn:
        if user["is_superadmin"] and organization_id is None:
            raise HTTPException(status_code=400, detail="X-Organization-ID is required for superadmin requests")
        if organization_id:
            try:
                org_id = UUID(organization_id)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid organization ID")
            membership = conn.execute(
                """SELECT o.id, o.name, o.status, m.role
                   FROM organizations o
                   LEFT JOIN organization_memberships m
                     ON m.organization_id = o.id AND m.user_id = %s
                   WHERE o.id = %s""",
                (user["id"], org_id),
            ).fetchone()
            if not membership or (not user["is_superadmin"] and membership[3] is None):
                raise HTTPException(status_code=403, detail="No access to this organization")
        else:
            memberships = conn.execute(
                """SELECT o.id, o.name, o.status, m.role
                   FROM organizations o
                   JOIN organization_memberships m ON m.organization_id = o.id
                   WHERE m.user_id = %s AND o.status = 'active'""",
                (user["id"],),
            ).fetchall()
            if len(memberships) != 1:
                raise HTTPException(status_code=400, detail="Select an organization using X-Organization-ID")
            membership = memberships[0]
        if membership[2] != "active":
            raise HTTPException(status_code=403, detail="Organization is not active")
    return {"id": membership[0], "name": membership[1], "role": membership[3], "user": user}


def require_roles(*allowed: str):
    def dependency(context: Annotated[dict, Depends(get_tenant_context)]) -> dict:
        if context["role"] not in allowed and not context["user"]["is_superadmin"]:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return context
    return dependency


@app.get("/health/live", tags=["health"])
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
def readiness() -> dict[str, str]:
    try:
        with db_connect() as conn:
            conn.execute("SELECT 1")
        return {"status": "ready"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")


@app.get("/api/v1/platform", tags=["platform"])
def platform() -> dict[str, str]:
    return {
        "product": "JAI",
        "version": APP_VERSION,
        "mode": "private-local-ai",
        "tenant_model": "multi-tenant-capable",
        "database": "postgresql",
        "vector_store": "pgvector",
    }


@app.post("/api/v1/setup/bootstrap", status_code=201, tags=["setup"])
def bootstrap(payload: BootstrapRequest) -> dict:
    require_runtime_secrets()
    if not BOOTSTRAP_TOKEN or len(BOOTSTRAP_TOKEN) < 24:
        raise HTTPException(status_code=503, detail="Bootstrap is disabled: configure a strong JAI_BOOTSTRAP_TOKEN")
    # Constant-time comparison avoids leaking token-prefix information.
    import hmac
    if not hmac.compare_digest(payload.bootstrap_token, BOOTSTRAP_TOKEN):
        raise HTTPException(status_code=403, detail="Invalid bootstrap token")

    with db_connect() as conn:
        existing = conn.execute("SELECT EXISTS(SELECT 1 FROM users)").fetchone()[0]
        if existing:
            raise HTTPException(status_code=409, detail="Initial setup has already been completed")
        email = str(payload.admin_email).lower()
        password_digest = password_hash.hash(payload.admin_password)
        row = conn.execute(
            """INSERT INTO organizations (name, slug)
               VALUES (%s, %s) RETURNING id""",
            (payload.organization_name, payload.organization_slug),
        ).fetchone()
        org_id = row[0]
        conn.execute("SELECT set_config('jai.organization_id', %s, true)", (str(org_id),))
        user_id = conn.execute(
            """INSERT INTO users (email, password_hash, display_name, is_superadmin)
               VALUES (%s, %s, %s, TRUE) RETURNING id""",
            (email, password_digest, payload.admin_name),
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO organization_memberships (organization_id, user_id, role) VALUES (%s, %s, 'owner')",
            (org_id, user_id),
        )
        conn.execute(
            "INSERT INTO locations (organization_id, name, code) VALUES (%s, %s, %s)",
            (org_id, payload.first_location_name, payload.first_location_code.upper()),
        )
        conn.execute(
            """INSERT INTO audit_events (organization_id, actor_user_id, action, resource_type, outcome)
               VALUES (%s, %s, 'platform.bootstrap', 'organization', 'success')""",
            (org_id, user_id),
        )
    return {"status": "created", "organization_id": str(org_id), "admin_user_id": str(user_id)}


@app.post("/api/v1/auth/token", tags=["authentication"])
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> dict:
    with db_connect() as conn:
        row = conn.execute(
            """SELECT id, password_hash, is_active
               FROM users WHERE lower(email) = lower(%s)""",
            (form.username,),
        ).fetchone()
    if not row or not row[2] or not password_hash.verify(form.password, row[1]):
        raise HTTPException(status_code=401, detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return {
        "access_token": create_access_token(row[0]),
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_MINUTES * 60,
    }


@app.get("/api/v1/auth/me", tags=["authentication"])
def who_am_i(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    return user


@app.get("/api/v1/organizations", tags=["organizations"])
def list_organizations(user: Annotated[dict, Depends(get_current_user)]) -> list[dict]:
    with db_connect() as conn:
        if user["is_superadmin"]:
            rows = conn.execute(
                """SELECT id, name, slug, status FROM organizations
                   WHERE status = 'active'
                   ORDER BY name"""
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT o.id, o.name, o.slug, o.status
                   FROM organizations o
                   JOIN organization_memberships m ON m.organization_id = o.id
                   WHERE m.user_id = %s AND o.status = 'active'
                   ORDER BY o.name""",
                (user["id"],),
            ).fetchall()
    return [
        {"id": str(row[0]), "name": row[1], "slug": row[2], "status": row[3]}
        for row in rows
    ]


@app.get("/api/v1/organizations/current", tags=["organizations"])
def current_organization(context: Annotated[dict, Depends(get_tenant_context)]) -> dict:
    return {"id": str(context["id"]), "name": context["name"], "role": context["role"]}


@app.post("/api/v1/locations", status_code=201, tags=["locations"])
def create_location(
    payload: LocationCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin"))],
) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """INSERT INTO locations (organization_id, name, code)
               VALUES (%s, %s, %s) RETURNING id, name, code, status""",
            (context["id"], payload.name, payload.code.upper()),
        ).fetchone()
        conn.execute(
            """INSERT INTO audit_events (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'location.create', 'location', %s)""",
            (context["id"], context["user"]["id"], str(row[0])),
        )
    return {"id": str(row[0]), "name": row[1], "code": row[2], "status": row[3]}


@app.get("/api/v1/locations", tags=["locations"])
def list_locations(context: Annotated[dict, Depends(get_tenant_context)]) -> list[dict]:
    with db_connect(context["id"]) as conn:
        rows = conn.execute(
            """SELECT id, name, code, status FROM locations
               WHERE organization_id = %s ORDER BY name""",
            (context["id"],),
        ).fetchall()
    return [{"id": str(r[0]), "name": r[1], "code": r[2], "status": r[3]} for r in rows]


@app.post("/api/v1/customers", status_code=201, tags=["CRM"])
def create_customer(
    payload: CustomerCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin", "manager", "staff"))],
) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """INSERT INTO customers
               (organization_id, customer_code, full_name, mobile, email, city, marketing_consent)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING id, customer_code, full_name, mobile, email, city, marketing_consent, created_at""",
            (context["id"], payload.customer_code, payload.full_name, payload.mobile,
             str(payload.email).lower() if payload.email else None, payload.city, payload.marketing_consent),
        ).fetchone()
        conn.execute(
            """INSERT INTO audit_events (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'customer.create', 'customer', %s)""",
            (context["id"], context["user"]["id"], str(row[0])),
        )
    return {
        "id": str(row[0]), "customer_code": row[1], "full_name": row[2],
        "mobile": row[3], "email": row[4], "city": row[5],
        "marketing_consent": row[6], "created_at": row[7].isoformat(),
    }


@app.get("/api/v1/customers", tags=["CRM"])
def list_customers(
    context: Annotated[dict, Depends(get_tenant_context)],
    limit: int = 50,
    offset: int = 0,
) -> dict:
    if not 1 <= limit <= 200 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination")
    with db_connect(context["id"]) as conn:
        total = conn.execute(
            "SELECT count(*) FROM customers WHERE organization_id = %s", (context["id"],)
        ).fetchone()[0]
        rows = conn.execute(
            """SELECT id, customer_code, full_name, mobile, email, city, marketing_consent, created_at
               FROM customers WHERE organization_id = %s
               ORDER BY created_at DESC LIMIT %s OFFSET %s""",
            (context["id"], limit, offset),
        ).fetchall()
    return {
        "total": total,
        "items": [{
            "id": str(r[0]), "customer_code": r[1], "full_name": r[2],
            "mobile": r[3], "email": r[4], "city": r[5],
            "marketing_consent": r[6], "created_at": r[7].isoformat(),
        } for r in rows],
    }


@app.get("/api/v1/sales", tags=["sales"])
def list_sales(
    context: Annotated[dict, Depends(get_tenant_context)],
    limit: int = 50,
    offset: int = 0,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    location_id: UUID | None = None,
) -> dict:
    if not 1 <= limit <= 200 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination")
    for value in (start_at, end_at):
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise HTTPException(status_code=422, detail="Date filters must include a timezone offset")
    if start_at and end_at and start_at > end_at:
        raise HTTPException(status_code=422, detail="start_at must be earlier than or equal to end_at")

    organization_id = context["id"]
    with db_connect(context["id"]) as conn:
        filters = (organization_id, start_at, start_at, end_at, end_at, location_id, location_id)
        total = conn.execute(
            """SELECT count(*) FROM sales
               WHERE organization_id = %s
                 AND (%s::timestamptz IS NULL OR sale_at >= %s)
                 AND (%s::timestamptz IS NULL OR sale_at <= %s)
                 AND (%s::uuid IS NULL OR location_id = %s)""",
            filters,
        ).fetchone()[0]
        rows = conn.execute(
            """SELECT id, external_sale_id, location_id, customer_id, sale_at,
                      gross_amount, discount_amount, net_amount, currency
               FROM sales
               WHERE organization_id = %s
                 AND (%s::timestamptz IS NULL OR sale_at >= %s)
                 AND (%s::timestamptz IS NULL OR sale_at <= %s)
                 AND (%s::uuid IS NULL OR location_id = %s)
               ORDER BY sale_at DESC
               LIMIT %s OFFSET %s""",
            (*filters, limit, offset),
        ).fetchall()
    return {
        "total": total,
        "items": [{
            "id": str(row[0]),
            "external_sale_id": row[1],
            "location_id": str(row[2]) if row[2] else None,
            "customer_id": str(row[3]) if row[3] else None,
            "sale_at": row[4].isoformat(),
            "gross_amount": str(row[5]),
            "discount_amount": str(row[6]),
            "net_amount": str(row[7]),
            "currency": row[8].strip(),
        } for row in rows],
    }


@app.get("/api/v1/analytics/overview", tags=["analytics"])
def analytics_overview(context: Annotated[dict, Depends(get_tenant_context)]) -> dict:
    with db_connect(context["id"]) as conn:
        sales_rows = conn.execute(
            """SELECT currency, count(*), coalesce(sum(net_amount), 0), coalesce(avg(net_amount), 0)
               FROM sales
               WHERE organization_id = %s
               GROUP BY currency
               ORDER BY currency""",
            (context["id"],),
        ).fetchall()
        customer_count = conn.execute(
            "SELECT count(*) FROM customers WHERE organization_id = %s", (context["id"],)
        ).fetchone()[0]
        location_count = conn.execute(
            "SELECT count(*) FROM locations WHERE organization_id = %s AND status = 'active'",
            (context["id"],),
        ).fetchone()[0]
    return {
        "sales_count": sum(int(row[1]) for row in sales_rows),
        "sales_by_currency": [
            {
                "currency": row[0].strip(),
                "sales_count": int(row[1]),
                "net_sales": str(row[2]),
                "average_sale": str(row[3]),
            }
            for row in sales_rows
        ],
        "customer_count": customer_count,
        "active_location_count": location_count,
        "note": "Sales values are lifetime totals; date filters and reconciliation are planned.",
    }


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@app.post("/api/v1/organizations", status_code=201, tags=["organizations"])
def create_organization(
    payload: OrganizationCreate,
    user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    if not user["is_superadmin"]:
        raise HTTPException(status_code=403, detail="Platform administrator role required")
    with db_connect() as conn:
        org_id = conn.execute(
            "INSERT INTO organizations (name, slug) VALUES (%s, %s) RETURNING id",
            (payload.name, payload.slug),
        ).fetchone()[0]
        conn.execute("SELECT set_config('jai.organization_id', %s, true)", (str(org_id),))
        conn.execute(
            "INSERT INTO organization_memberships (organization_id, user_id, role) VALUES (%s, %s, 'owner')",
            (org_id, user["id"]),
        )
        conn.execute(
            """INSERT INTO audit_events (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'organization.create', 'organization', %s)""",
            (org_id, user["id"], str(org_id)),
        )
    return {"id": str(org_id), "name": payload.name, "slug": payload.slug, "status": "active"}


class ProductCreate(BaseModel):
    sku: str = Field(min_length=1, max_length=80, pattern=r".*\S.*")
    name: str = Field(min_length=1, max_length=200, pattern=r".*\S.*")
    category: str | None = Field(default=None, max_length=100)


@app.post("/api/v1/products", status_code=201, tags=["products"])
def create_product(
    payload: ProductCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin", "manager"))],
) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """INSERT INTO products (organization_id, sku, name, category)
               VALUES (%s, %s, %s, %s)
               RETURNING id, sku, name, category, active, created_at""",
            (context["id"], payload.sku.strip(), payload.name.strip(), payload.category),
        ).fetchone()
        conn.execute(
            """INSERT INTO audit_events
               (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'product.create', 'product', %s)""",
            (context["id"], context["user"]["id"], str(row[0])),
        )
    return {
        "id": str(row[0]), "sku": row[1], "name": row[2],
        "category": row[3], "active": row[4], "created_at": row[5].isoformat(),
    }


@app.get("/api/v1/products", tags=["products"])
def list_products(
    context: Annotated[dict, Depends(get_tenant_context)],
    limit: int = 50,
    offset: int = 0,
    active_only: bool = True,
) -> dict:
    if not 1 <= limit <= 200 or offset < 0:
        raise HTTPException(status_code=400, detail="Invalid pagination")
    with db_connect(context["id"]) as conn:
        total = conn.execute(
            """SELECT count(*) FROM products
               WHERE organization_id = %s AND (%s = FALSE OR active = TRUE)""",
            (context["id"], active_only),
        ).fetchone()[0]
        rows = conn.execute(
            """SELECT id, sku, name, category, active, created_at FROM products
               WHERE organization_id = %s AND (%s = FALSE OR active = TRUE)
               ORDER BY created_at DESC LIMIT %s OFFSET %s""",
            (context["id"], active_only, limit, offset),
        ).fetchall()
    return {
        "total": total,
        "items": [{
            "id": str(row[0]), "sku": row[1], "name": row[2],
            "category": row[3], "active": row[4], "created_at": row[5].isoformat(),
        } for row in rows],
    }


class SaleItemInput(BaseModel):
    product_id: UUID
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit_price: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)


class SaleCreate(BaseModel):
    external_sale_id: str = Field(min_length=1, max_length=100)
    location_id: UUID
    customer_id: UUID | None = None
    sale_at: datetime
    currency: str = Field(default="INR", min_length=3, max_length=3, pattern=r"^[A-Z]{3}$")
    items: list[SaleItemInput] = Field(min_length=1, max_length=100)


@app.post("/api/v1/sales", status_code=201, tags=["sales", "loyalty"])
def create_sale(
    payload: SaleCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin", "manager", "staff"))],
) -> dict:
    if payload.sale_at.tzinfo is None or payload.sale_at.utcoffset() is None:
        raise HTTPException(status_code=422, detail="sale_at must include a timezone offset")

    organization_id = context["id"]
    item_values = []
    gross = Decimal("0.00")
    total_discount = Decimal("0.00")
    product_ids = [item.product_id for item in payload.items]

    for item in payload.items:
        line_gross = (item.quantity * item.unit_price).quantize(Decimal("0.01"))
        if item.discount_amount > line_gross:
            raise HTTPException(status_code=422, detail="An item discount cannot exceed its line value")
        line_total = line_gross - item.discount_amount
        gross += line_gross
        total_discount += item.discount_amount
        item_values.append((item, line_gross, line_total))

    net = gross - total_discount
    with db_connect(context["id"]) as conn:
        if conn.execute(
            "SELECT 1 FROM locations WHERE id = %s AND organization_id = %s AND status = 'active'",
            (payload.location_id, organization_id),
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Active location not found in this organization")
        if payload.customer_id and conn.execute(
            "SELECT 1 FROM customers WHERE id = %s AND organization_id = %s",
            (payload.customer_id, organization_id),
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Customer not found in this organization")
        found_products = conn.execute(
            "SELECT id FROM products WHERE organization_id = %s AND id = ANY(%s) AND active = TRUE",
            (organization_id, product_ids),
        ).fetchall()
        if len({row[0] for row in found_products}) != len(set(product_ids)):
            raise HTTPException(status_code=404, detail="One or more products are unavailable in this organization")
        if conn.execute(
            "SELECT 1 FROM sales WHERE organization_id = %s AND external_sale_id = %s",
            (organization_id, payload.external_sale_id),
        ).fetchone():
            raise HTTPException(status_code=409, detail="This external sale ID has already been imported")

        sale_id = conn.execute(
            """INSERT INTO sales
               (organization_id, location_id, customer_id, external_sale_id, sale_at,
                gross_amount, discount_amount, net_amount, currency)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
               RETURNING id""",
            (organization_id, payload.location_id, payload.customer_id, payload.external_sale_id,
             payload.sale_at, gross, total_discount, net, payload.currency),
        ).fetchone()[0]

        for item, line_gross, line_total in item_values:
            conn.execute(
                """INSERT INTO sale_items
                   (organization_id, sale_id, product_id, quantity, unit_price, discount_amount, line_total)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (organization_id, sale_id, item.product_id, item.quantity, item.unit_price,
                 item.discount_amount, line_total),
            )

        points_earned = 0
        if payload.customer_id:
            loyalty = conn.execute(
                """SELECT is_active, points_per_100_currency
                   FROM loyalty_program_settings WHERE organization_id = %s""",
                (organization_id,),
            ).fetchone()
            if loyalty and loyalty[0]:
                points_earned = int(
                    (net / Decimal("100") * loyalty[1]).to_integral_value(rounding=ROUND_DOWN)
                )
                if points_earned > 0:
                    conn.execute(
                        """INSERT INTO loyalty_accounts (organization_id, customer_id)
                           VALUES (%s, %s) ON CONFLICT (customer_id) DO NOTHING""",
                        (organization_id, payload.customer_id),
                    )
                    account_id = conn.execute(
                        """SELECT id FROM loyalty_accounts
                           WHERE organization_id = %s AND customer_id = %s FOR UPDATE""",
                        (organization_id, payload.customer_id),
                    ).fetchone()[0]
                    conn.execute(
                        """INSERT INTO loyalty_transactions
                           (organization_id, loyalty_account_id, type, points, reference_type, reference_id, description)
                           VALUES (%s, %s, 'earn', %s, 'sale', %s, 'Points earned from sale')""",
                        (organization_id, account_id, points_earned, str(sale_id)),
                    )
                    conn.execute(
                        """UPDATE loyalty_accounts
                           SET points_balance = points_balance + %s, updated_at = now()
                           WHERE id = %s AND organization_id = %s""",
                        (points_earned, account_id, organization_id),
                    )

        conn.execute(
            """INSERT INTO audit_events
               (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'sale.create', 'sale', %s)""",
            (organization_id, context["user"]["id"], str(sale_id)),
        )

    return {
        "id": str(sale_id),
        "external_sale_id": payload.external_sale_id,
        "gross_amount": str(gross),
        "discount_amount": str(total_discount),
        "net_amount": str(net),
        "currency": payload.currency,
        "items_count": len(item_values),
        "loyalty_points_earned": points_earned,
    }


@app.get("/api/v1/customers/{customer_id}/loyalty", tags=["loyalty"])
def customer_loyalty(
    customer_id: UUID,
    context: Annotated[dict, Depends(get_tenant_context)],
) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """SELECT la.id, la.tier, la.points_balance
               FROM loyalty_accounts la
               JOIN customers c ON c.id = la.customer_id
               WHERE la.organization_id = %s AND la.customer_id = %s
                 AND c.organization_id = %s""",
            (context["id"], customer_id, context["id"]),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Loyalty account not found")
        transactions = conn.execute(
            """SELECT type, points, description, created_at
               FROM loyalty_transactions
               WHERE organization_id = %s AND loyalty_account_id = %s
               ORDER BY created_at DESC LIMIT 20""",
            (context["id"], row[0]),
        ).fetchall()
    return {
        "account_id": str(row[0]),
        "tier": row[1],
        "points_balance": row[2],
        "recent_transactions": [
            {"type": t[0], "points": t[1], "description": t[2], "created_at": t[3].isoformat()}
            for t in transactions
        ],
    }


class UserCreate(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=256)
    role: str = Field(default="staff", pattern=r"^(admin|manager|analyst|staff|viewer|owner)$")


@app.post("/api/v1/users", status_code=201, tags=["users", "RBAC"])
def create_user(
    payload: UserCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin"))],
) -> dict:
    if payload.role == "owner" and context["role"] != "owner" and not context["user"]["is_superadmin"]:
        raise HTTPException(status_code=403, detail="Only an organization owner can assign the owner role")
    email = str(payload.email).lower()
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE lower(email) = lower(%s)",
            (email,),
        ).fetchone()
        if row:
            user_id = row[0]
        else:
            user_id = conn.execute(
                """INSERT INTO users (email, password_hash, display_name)
                   VALUES (%s, %s, %s) RETURNING id""",
                (email, password_hash.hash(payload.password), payload.display_name),
            ).fetchone()[0]
        existing_membership = conn.execute(
            """SELECT role FROM organization_memberships
               WHERE organization_id = %s AND user_id = %s""",
            (context["id"], user_id),
        ).fetchone()
        if existing_membership:
            raise HTTPException(status_code=409, detail="User is already a member of this organization")
        conn.execute(
            """INSERT INTO organization_memberships (organization_id, user_id, role)
               VALUES (%s, %s, %s)""",
            (context["id"], user_id, payload.role),
        )
        conn.execute(
            """INSERT INTO audit_events
               (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'user.invite', 'user', %s)""",
            (context["id"], context["user"]["id"], str(user_id)),
        )
    return {"user_id": str(user_id), "email": email, "display_name": payload.display_name, "role": payload.role}


class LoyaltySettingsUpdate(BaseModel):
    program_name: str = Field(min_length=2, max_length=100)
    is_active: bool = True
    points_per_100_currency: Decimal = Field(ge=0, max_digits=10, decimal_places=4)
    minimum_redemption_points: int = Field(ge=0, le=100000000)


@app.get("/api/v1/loyalty/settings", tags=["loyalty"])
def get_loyalty_settings(context: Annotated[dict, Depends(get_tenant_context)]) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """SELECT program_name, is_active, points_per_100_currency, minimum_redemption_points
               FROM loyalty_program_settings WHERE organization_id = %s""",
            (context["id"],),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Loyalty program settings not found")
    return {
        "program_name": row[0],
        "is_active": row[1],
        "points_per_100_currency": str(row[2]),
        "minimum_redemption_points": row[3],
    }


@app.put("/api/v1/loyalty/settings", tags=["loyalty"])
def update_loyalty_settings(
    payload: LoyaltySettingsUpdate,
    context: Annotated[dict, Depends(require_roles("owner", "admin"))],
) -> dict:
    with db_connect(context["id"]) as conn:
        row = conn.execute(
            """UPDATE loyalty_program_settings
               SET program_name = %s, is_active = %s, points_per_100_currency = %s,
                   minimum_redemption_points = %s, updated_at = now()
               WHERE organization_id = %s
               RETURNING program_name, is_active, points_per_100_currency, minimum_redemption_points""",
            (payload.program_name, payload.is_active, payload.points_per_100_currency,
             payload.minimum_redemption_points, context["id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Loyalty program settings not found")
        conn.execute(
            """INSERT INTO audit_events
               (organization_id, actor_user_id, action, resource_type, outcome)
               VALUES (%s, %s, 'loyalty.settings.update', 'loyalty_program', 'success')""",
            (context["id"], context["user"]["id"]),
        )
    return {
        "program_name": row[0],
        "is_active": row[1],
        "points_per_100_currency": str(row[2]),
        "minimum_redemption_points": row[3],
    }



class KnowledgeDocumentCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=20, max_length=200000)
    source_type: str = Field(default="manual_text", max_length=40)
    source_uri: str | None = Field(default=None, max_length=500)


class AIChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class AIChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=4000)
    history: list[AIChatTurn] = Field(default_factory=list, max_length=10)



@app.get("/api/v1/ai/status", tags=["AI"])
def ai_status(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    status_data = get_runtime_status()
    status_data["chat_ready"] = bool(
        status_data["runtime_available"] and status_data["chat_model_available"]
    )
    status_data["embedding_ready"] = bool(
        status_data["runtime_available"] and status_data["embedding_model_available"]
    )
    return status_data


@app.get("/api/v1/knowledge/documents", tags=["knowledge"])
def list_knowledge_documents(
    context: Annotated[dict, Depends(get_tenant_context)],
) -> dict:
    with db_connect(context["id"]) as conn:
        rows = conn.execute(
            """SELECT id, title, source_type, source_uri, status, created_at
               FROM knowledge_documents
               ORDER BY created_at DESC"""
        ).fetchall()
    return {
        "items": [
            {
                "id": str(row[0]),
                "title": row[1],
                "source_type": row[2],
                "source_uri": row[3],
                "status": row[4],
                "created_at": row[5].isoformat(),
            }
            for row in rows
        ]
    }


@app.post("/api/v1/knowledge/documents", status_code=201, tags=["knowledge"])
def create_knowledge_document(
    payload: KnowledgeDocumentCreate,
    context: Annotated[dict, Depends(require_roles("owner", "admin", "manager"))],
) -> dict:
    try:
        prepared = prepare_document(payload.content)
        with db_connect(context["id"]) as conn:
            return store_document(
                conn,
                context["id"],
                context["user"]["id"],
                payload.title,
                payload.source_type,
                payload.source_uri,
                prepared,
            )
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.delete("/api/v1/knowledge/documents/{document_id}", tags=["knowledge"])
def delete_knowledge_document(
    document_id: UUID,
    context: Annotated[dict, Depends(require_roles("owner", "admin", "manager"))],
) -> dict:
    with db_connect(context["id"]) as conn:
        deleted = conn.execute(
            """DELETE FROM knowledge_documents
               WHERE id = %s
               RETURNING id""",
            (document_id,),
        ).fetchone()
        if not deleted:
            raise HTTPException(status_code=404, detail="Knowledge document not found")
        conn.execute(
            """INSERT INTO audit_events
               (organization_id, actor_user_id, action, resource_type, resource_id)
               VALUES (%s, %s, 'knowledge.document.delete', 'knowledge_document', %s)""",
            (context["id"], context["user"]["id"], str(document_id)),
        )
    return {"deleted": True, "id": str(document_id)}


@app.post("/api/v1/ai/chat", tags=["AI"])
def ai_chat(
    payload: AIChatRequest,
    context: Annotated[dict, Depends(get_tenant_context)],
) -> dict:
    try:
        return run_chat(
            lambda: ai_db_connect(context["id"]),
            context["id"],
            context["user"]["id"],
            payload.question.strip(),
            [{"role": turn.role, "content": turn.content} for turn in payload.history],
        )
    except AIServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
