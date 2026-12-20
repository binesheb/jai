# JAI Commercial POC

## Objective

Demonstrate that JAI can be installed privately and provide a reusable business foundation without sending business data to a cloud LLM.

## Required demo flow

1. Install the stack on a clean supported machine.
2. Start PostgreSQL/pgvector, Redis, tracked migrations, API and the Nginx web workspace.
3. Open the local JAI web workspace and complete one-time organization, administrator and first-location setup.
4. Sign in and select the organization.
5. Create locations, customers and products.
6. Record sales and inspect the sales register.
7. Configure the loyalty programme and verify points earned from sales.
8. Display management KPIs.
9. Ask the local AI for a sales analysis (local AI runtime integration is a later POC gate).
10. Search a company document with local RAG (RAG integration is a later POC gate).
11. Verify tenant isolation.
12. Inspect audit events.
13. Back up the database.
14. Restore the backup to a clean environment.
15. Run the same deployment with Internet access disabled after installation.

## First-time setup

The Windows installer generates separate PostgreSQL administrator and application credentials plus a one-time bootstrap token in the local `.env` file.

Open the web workspace (default: `http://localhost:8080`), select **First-time setup**, and provide the bootstrap token. Retrieve it locally with:

```powershell
(Get-Content .env | Where-Object { $_ -match '^JAI_BOOTSTRAP_TOKEN=' }) -replace '^JAI_BOOTSTRAP_TOKEN=', ''
```

The API uses the restricted application database role. The migration runner alone receives the database administrator credentials.

## Data policy

The POC must use synthetic or explicitly approved test data. Do not import real customer or employee records until security and restore testing are complete.

## POC hardware

Recommended:

- 64 GB RAM
- 8–12 CPU cores
- 2 TB NVMe
- NVIDIA GPU with 16 GB+ VRAM preferred

The exact local model is selected after benchmarking the target GPU and RAM.

## Completion gate

The POC is not considered complete merely because the containers start. It must pass functional, security, tenant-isolation, AI-tool authorization and backup/restore tests.
