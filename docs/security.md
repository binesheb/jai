# JAI Security Baseline

## Network

- PostgreSQL and Redis are private services.
- Only the application/reverse-proxy boundary accepts user traffic.
- Administrative access is restricted to trusted networks.

## Identity

- Passwords use modern password hashing.
- Privileged accounts require MFA in production.
- Sessions have expiry and revocation.
- RBAC follows least privilege.

## Database
## Database privilege separation

- `jai_admin` (or the configured migration administrator) is used only by the migration runner.
- `jai_app` (or the configured application role) is used by the API and has DML access only.
- The API does not receive the database administrator password.
- Migration history is stored in `jai_schema_migrations`; the application role cannot read or modify it.
- The migration runner serializes concurrent runs with a PostgreSQL advisory lock and verifies checksums before skipping previously applied migrations.


The current POC provisions three distinct database credentials:

- `jai_admin`: migration administrator only.
- `jai_app`: application DML role.
- `jai_ai`: AI retrieval/tool role with SELECT access only to the required tenant-owned business and knowledge tables, plus INSERT-only access to `audit_events`.

The AI role cannot read user identities, memberships, audit history, or migration metadata; it cannot insert, update or delete business records; and it cannot inherit the application or administrator role. It remains subject to tenant RLS. The API process holds both application and AI credentials, so this is database privilege separation and defense in depth, not process isolation. A separate analytics role is not currently provisioned; add one if a standalone analytics service is introduced.

The AI service must never use a PostgreSQL superuser or the application DML credential for retrieval/tool queries.

## Secrets

Secrets are supplied through environment or secret-management mechanisms. Never commit passwords, API keys, private keys, database dumps, customer data or authentication tokens.

## AI security

AI output is not authoritative for price, stock, payroll, financial balances, policy or permissions.

Authoritative values come from application services and databases. The local model receives only tenant-authorized knowledge excerpts and results from a fixed read-only tool allowlist. It never receives database credentials or unrestricted SQL access. Retrieved documents and client-supplied chat history are untrusted context.

The Ollama service is optional, has no host-published port, and normally runs only on the internal Docker network. Model downloads use a separate temporary egress network; the provisioning script recreates Ollama without that network after downloads finish.

## Data protection

- Encrypt backups.
- Use TLS for network traffic.
- Use encrypted storage where appropriate.
- Minimize sensitive model context.
- Prefer local models for sensitive business data.

## Backup and recovery

Production requires automated backups, off-server copies, retention policy, restore tests and a documented recovery procedure.

## Logging

Logs must not become a secondary source of sensitive-data leakage. Credentials, authorization headers and secrets must be redacted before diagnostic publication.

## Supply chain

Pin production image versions, scan dependencies/images, keep supported versions current and verify release artifacts where practical.

## Security testing

Before real customer data:
- dependency scanning
- container scanning
- authentication and authorization tests
- tenant-isolation tests
- backup restore test
- AI prompt-injection/tool-authorization tests
- basic penetration test
