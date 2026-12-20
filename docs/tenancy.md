# Tenancy and Data Isolation

JAI must prevent one company from accessing another company's data.

## Tenant identity

The authenticated request establishes organization context:

```
Authenticated user
        |
        v
Membership
        |
        v
Organization / Tenant
        |
        v
Authorized resources
```

Never trust a tenant identifier supplied only by a browser form, URL or request body.

## Database isolation levels

### Level 1 — Shared database
Lower-cost multi-tenant deployments use organization-scoped records and strict authorization.

### Level 2 — Separate database
For customers requiring stronger logical isolation.

### Level 3 — Dedicated instance
For high-security or enterprise customers.

## Row-level security

PostgreSQL Row Level Security is enabled for tenant-owned business tables, including locations, customers, products, sales, sale items, loyalty records, audit events and knowledge records. Each tenant-scoped API transaction sets the organization context with transaction-local scope. Missing context exposes no tenant rows. RLS is an additional control and does not replace application authorization.

The API establishes tenant context only after validating the authenticated user's organization membership. Both the application role and the dedicated `jai_ai` role use transaction-local tenant context and remain subject to RLS. The AI role can read only the columns required by its fixed tool allowlist and can append audit events; it cannot access customer contact/birthday fields, user identities or write business records. Transaction-local settings are defense in depth, not a trust boundary against a fully compromised API process that holds both credentials. Customers requiring isolation against that threat should use a dedicated database or dedicated JAI instance.

## AI isolation

AI retrieval is tenant-scoped. A knowledge search can retrieve only documents the authenticated identity is authorized to access. Embeddings retain the ownership metadata of their source documents.

## Audit

Sensitive actions record organization, actor, action, resource, timestamp, outcome and correlation ID. Secrets must not be written to audit logs.
