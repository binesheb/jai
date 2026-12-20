# JAI Security Baseline

## Network

- PostgreSQL and Redis are private services.
- Only the application/reverse-proxy boundary accepts user traffic.
- Administrative access is restricted to trusted networks.

## Identity

- Passwords use Argon2 password hashing.
- Access tokens expire.
- Initial tenant role checks are implemented.
- MFA for privileged accounts, revocable sessions and a complete role-permission matrix are production gates; they are not implemented in this POC.

## Database privilege separation

- `jai_admin` (or the configured migration administrator) is used only by the migration runner.
- `jai_app` (or the configured application role) is used by the API and has DML access only.
- The API does not receive the database administrator password.
- Migration history is stored in `jai_schema_migrations`; the application role cannot read or modify it.
- The migration runner serializes concurrent runs with a PostgreSQL advisory lock and verifies checksums before skipping previously applied migrations.


The current POC provisions three distinct database credentials:

- `jai_admin`: migration administrator only.
- `jai_app`: application DML role.
- `jai_ai`: AI retrieval/tool role with column-scoped SELECT access only to the fields required by the fixed tools, plus column-scoped INSERT access for audit events.

The AI role cannot read user identities, memberships, audit history, or migration metadata; it cannot insert, update or delete business records; and it cannot inherit the application or administrator role. It remains subject to tenant RLS. The API process holds both application and AI credentials, so this is database privilege separation and defense in depth, not process isolation. A separate analytics role is not currently provisioned; add one if a standalone analytics service is introduced.

The AI service must never use a PostgreSQL superuser or the application DML credential for retrieval/tool queries.

## Secrets

Secrets are supplied through environment or secret-management mechanisms. Never commit passwords, API keys, private keys, database dumps, customer data or authentication tokens.

## AI security

AI output is not authoritative for price, stock, payroll, financial balances, policy or permissions.

Authoritative values come from application services and databases. AI writes require typed tools with authorization, validation and audit.

## Data protection

The default deployment keeps PostgreSQL, Redis, the API and Ollama on a private Docker network and binds the web gateway to loopback. The default gateway is HTTP, so it must remain behind a trusted local/reverse-proxy boundary.

Production requirements:
- Encrypt backups and maintain off-server copies.
- Terminate TLS at a trusted ingress.
- Use encrypted storage where appropriate.
- Minimize sensitive model context.
- Prefer local models for sensitive business data.

## Backup and recovery

Production requires automated backups, off-server copies, retention policy, restore tests and a documented recovery procedure.

## Logging

Logs must not become a secondary source of sensitive-data leakage. Credentials, authorization headers and secrets must be redacted before diagnostic publication.

## Supply chain

Current images are version-tagged, but not all are pinned by immutable digest. Before production, pin image digests, scan dependencies and container images, keep supported versions current and verify release artifacts where practical.

## Security testing

Implemented POC evidence includes API contract tests, two-tenant RLS assertions, staff RBAC checks, AI tool-call limits and a prompt-injection boundary regression test.

Remaining before real customer data:
- Container image vulnerability scanning (Python dependencies are audited in PR CI with `pip-audit`, Bandit performs Python static security analysis, and Dependabot checks Python, Docker and GitHub Actions weekly).
- A complete authentication/authorization matrix and privileged-account MFA.
- Production backup/restore drill.
- Broader AI prompt-injection and tool-authorization testing on the selected local model.
- Independent penetration test.
