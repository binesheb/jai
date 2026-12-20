# JAI API

FastAPI application boundary for the reusable JAI private business platform.

The API is the authority for authentication, tenant authorization, business operations and audit. The local model never receives database credentials or unrestricted SQL access.

## Local run

```bash
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

## Core endpoints

- `GET /health/live`
- `GET /health/ready`
- `GET /api/v1/platform`
- `POST /api/v1/setup/bootstrap`
- `POST /api/v1/auth/token`
- `GET /api/v1/organizations`
- `GET /api/v1/locations`
- `GET /api/v1/customers`
- `GET /api/v1/products`
- `GET /api/v1/sales`
- `GET /api/v1/analytics/overview`
- `GET /api/v1/loyalty/settings`

## Local AI

The optional Ollama runtime is started with the `ai` Compose profile. The API reads:

- `JAI_OLLAMA_BASE_URL`
- `JAI_CHAT_MODEL`
- `JAI_EMBEDDING_MODEL`
- `JAI_AI_DB_USER`
- `JAI_AI_DB_PASSWORD`

The AI query path uses the separate `jai_ai` database role. It can read only the required columns in tenant-owned business and knowledge tables and append audit events; it cannot read customer contact/birthday fields or modify business records. The migration runner provisions this role and its grants.

AI endpoints:

- `GET /api/v1/ai/status`
- `POST /api/v1/ai/chat`
- `GET /api/v1/knowledge/documents`
- `POST /api/v1/knowledge/documents`
- `DELETE /api/v1/knowledge/documents/{document_id}`

Knowledge text is embedded locally and stored in tenant-scoped PostgreSQL/pgvector tables. The model can request only fixed, read-only application tools for sales summaries, location sales, customer loyalty and top products.

See [Local AI Architecture](../../docs/local-ai.md) for model provisioning, network isolation, RAG and security details.

No customer data is required to run the API foundation tests.
