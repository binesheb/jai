# jai — Implementation Roadmap

**Canonical roadmap** · 2026-12-14 · **NOT ASSESSED**

Repository: `binesheb/jai`. Document actual scope, users, platforms, data classification, interfaces, integrations and lifecycle from repository evidence; unknowns remain NOT ASSESSED.

## Industry baseline

- [NIST SSDF SP 800-218 v1.1](https://csrc.nist.gov/pubs/sp/800/218/final): secure SDLC.
- [OWASP ASVS 5.0.0](https://asvs.owasp.org/), [OWASP Top 10](https://owasp.org/www-project-top-ten/) and [Cheat Sheets](https://cheatsheetseries.owasp.org/): web/API controls, with verification level chosen by risk.
- [CWE](https://cwe.mitre.org/): weakness classification.
- [SLSA v1.2](https://slsa.dev/spec/v1.2/) and [OpenSSF Scorecard](https://scorecard.dev/): source/build/release supply chain.
- Applicable [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks) and vendor hardening guidance.
- Adapt for installer, desktop, mobile, embedded, network, library or docs-only systems; this is not a certification claim.

## Requirements and architecture

- [ ] Locate authoritative PRD/product brief or record absence and whether needed.
- [ ] Trace requirements to source/config, tests and acceptance evidence.
- [ ] Reconcile stale/conflicting documentation and establish one authoritative source per topic.
- [ ] Document architecture, data flows, interfaces, trust boundaries, threat model and ADRs.
- [ ] Link related project, security, release, install and operations plans.

## Phased plan

| Phase | Deliverable / gate | Status |
|---|---|---|
| P0 Discovery | Inventory PRD, code, tests, dependencies, CI, deployment and docs | NOT ASSESSED |
| P1 Design | Architecture, threat model, data flows, ADRs, acceptance criteria | NOT ASSESSED |
| P2 Foundation | Reproducible build, config/secrets model, CI and test harness | NOT ASSESSED |
| P3 Implementation | Traceable delivery and acceptance tests | NOT ASSESSED |
| P4 Assurance | Security, SCA, static, integration, resilience and recovery checks | NOT ASSESSED |
| P5 Release | Version, release notes, SBOM, provenance/signing where feasible, deploy/rollback | NOT ASSESSED |
| P6 Operations | Monitoring, backup/restore, support and vulnerability response | NOT ASSESSED |

## Security and privacy

- [ ] Threat model assets, entry points, trust boundaries and abuse cases.
- [ ] Review authentication, authorization, least privilege and isolation where applicable.
- [ ] Validate inputs, file formats, injection defenses, rate limits and abuse controls.
- [ ] Scan secrets; protect credentials in source, logs, images, CI and artifacts.
- [ ] Review cryptography, key lifecycle, data minimization, retention, deletion and audit.
- [ ] Review dependencies, licenses, provenance, patch policy, CI permissions, protected branches and pinned workflows.
- [ ] Review host/container/network exposure, service accounts, filesystem permissions and backups.
- [ ] For firmware/device/installer: review signing, update integrity, rollback, privilege boundaries and recovery as relevant.
- [ ] Record findings with ID, severity, confidence, path/line, evidence, impact, control mapping, remediation, verification and residual risk.

## Quality and release gates

- [ ] Unit/integration/end-to-end and negative/authorization tests as relevant.
- [ ] Static analysis, lint/type checks, dependency/SCA, license and secret scans.
- [ ] IaC/container/device/configuration checks where applicable.
- [ ] SBOM and artifact integrity/provenance; signing where supported.
- [ ] Compatibility, performance and resilience checks as appropriate.
- [ ] Backup/restore, migration, rollback and DR rehearsal for stateful systems.
- [ ] Release requires CI evidence and no unresolved release-blocking findings.

## Operations and docs

Document prerequisites, install/configuration, ports/network flows, secrets, persistence, migrations, health checks, monitoring, backups/restore, updates, rollback, support and EOL. Maintain authoritative PRD, architecture/ADR, SECURITY, testing, deployment, operations and troubleshooting documents as needed; cross-link and avoid conflicting copies.

## Task register

Statuses: **NOT ASSESSED, OPEN, PLANNED, IN PROGRESS, BLOCKED, FIXED—UNVERIFIED, VERIFIED, ACCEPTED RISK**. VERIFIED requires implementation and test evidence, reviewer and date. Accepted risk requires rationale, approver and review date.

| ID | Task | Priority | Status | Acceptance evidence |
|---|---|---|---|---|
| ENG-001 | Repository and requirements baseline | High | NOT ASSESSED | Inventory and traceability |
| SEC-001 | Threat model and applicable security review | High | NOT ASSESSED | Threat model and mapped tests |
| QA-001 | Automated quality/security gates | High | NOT ASSESSED | Passing CI reports |
| OPS-001 | Deployment, rollback and recovery validation | High | NOT ASSESSED | Rehearsal or justified N/A |

For each finding include severity, confidence, exact path/line, evidence, impact, standard mapping, remediation, verification, dependency, known owner and residual risk.

## Change control

Documentation-only changes may proceed. Production, credentials, personal data, network exposure, firmware, destructive migrations and persistent storage changes require explicit approval, backup, change plan and rollback. Do not claim fixes without implementation and verification. Reassess every audit cycle; preserve history.

## Review log

| Date | Result |
|---|---|
| 2026-12-14 | Baseline created; project-specific status NOT ASSESSED pending evidence-based audit |


## Product roadmaps

The high-level project milestones are in [roadmap.md](roadmap.md); product stages and POC acceptance are in [product-roadmap.md](product-roadmap.md). This document remains the canonical engineering implementation, security, test and release governance register.

## Risk register and release exit criteria — 2026-12-17

### Risk register
| Risk | Severity | Status | Required evidence |
|---|---|---|---|
| Product scope and canonical roadmap drift across product roadmaps | Medium | NOT ASSESSED | Explicit cross-links and approved requirement traceability |
| Authentication, authorization and data handling | NOT ASSESSED | NOT ASSESSED | Identify actual application surfaces, data classes and trust boundaries |
| Dependency, license and supply-chain integrity | Medium | NOT ASSESSED | SCA, license report, SBOM and provenance |
| Deployment and recovery assumptions | Medium | NOT ASSESSED | Deployment runbook, rollback and restore evidence |

### Lifecycle and measurable release gates
Before release, identify the actual project type and deployment model, map PRD requirements to implementation and tests, record architecture decisions, run relevant unit/integration tests, static analysis, dependency and secret scans, review licenses, produce an SBOM, review CI least privilege and document deployment/rollback. Apply OWASP ASVS 5.0 only if web/API surfaces exist, selecting a proportionate level after data-flow and threat review; otherwise use platform-specific guidance.

### Ownership and residual risk
Owners, due dates, deployment details and test evidence are NOT ASSESSED unless recorded in the work register. This addendum does not assert implementation or compliance.


## Governance addendum — milestones, operations and observability

This addendum supplements the existing canonical roadmap. It does not claim implementation or verification of any control.

### Phased milestones and ownership

| Phase | Deliverable | Owner | Status | Dependencies | Acceptance evidence |
|---|---|---|---|---|---|
| 1. Requirements and design | Confirm lifecycle, PRD traceability, architecture, threat model and ADRs | NOT ASSIGNED | NOT ASSESSED | Product context | Reviewed requirement-to-component/test mapping and ADR record |
| 2. Implementation | Deliver prioritized features and remediation tasks with unit/integration/regression tests | NOT ASSIGNED | NOT ASSESSED | Phase 1 | Reproducible build and passing automated tests |
| 3. Security and quality | Complete SAST, SCA, secret, license, privacy and supply-chain reviews appropriate to project type | NOT ASSIGNED | NOT ASSESSED | Phase 2 | Scan evidence; critical/high findings dispositioned before release |
| 4. Release and operations | Validate deployment, rollback, monitoring, incident response and recovery | NOT ASSIGNED | NOT ASSESSED | Phase 3 | Release evidence, rollback rehearsal and restore evidence where stateful |

### Operations and observability

Define health checks, structured logs, metrics, error/latency or device-health signals, alert thresholds, audit events, escalation paths, retention limits and runbook links. Web services should monitor request/error/latency and authorization-denial rates; device/software-update projects should monitor update verification, activation, rollback and recovery; data-processing projects should monitor job freshness, failures and data-quality outcomes. Do not log credentials, tokens, personal data or raw customer/employee payloads unless explicitly necessary and protected. Current implementation and runtime evidence: NOT ASSESSED.

### Security and release gates

Use NIST SSDF SP 800-218 v1.1 as the SDLC baseline. For web/API components, select and document a proportionate OWASP ASVS 5.0.0 verification level and map applicable versioned requirements; classify weaknesses with CWE and use OWASP Top 10/Cheat Sheets. For other project types, use relevant CIS and platform/vendor hardening guidance. Review least-privilege CI, protected reviews, reproducible builds, unit/integration tests, SAST, SCA, secret scanning, license review, IaC/container scanning where applicable, SBOM, signed/provenanced artifacts where feasible, deployment/rollback and backup-restore evidence for stateful systems. Apply SLSA v1.2 and OpenSSF Scorecard practices proportionately. A checklist is not certification. Status remains NOT ASSESSED until test output, evidence reference, reviewer and date are recorded.

## First Windows acceptance gate: clean install and local login

The business foundation and local AI changes ([PR #14](https://github.com/binesheb/jai/pull/14), [PR #15](https://github.com/binesheb/jai/pull/15)) are merged. At baseline `6ca33dd9190d8b131911e1795b532a3eca4085e8`, [CI](https://github.com/binesheb/jai/actions/runs/50647758967), [validation](https://github.com/binesheb/jai/actions/runs/50647759103), and [incident workflow](https://github.com/binesheb/jai/actions/runs/50647759024) passed. That evidence does not certify a Windows installation.

| Gate | Status | Acceptance criteria |
|---|---|---|
| JAI-WIN-001: clean Windows install | OPEN | On a clean, supported Windows test host with Docker ready, record the checked-out candidate SHA. Review and run the checked-out `install.ps1` using the [README setup instructions](../README.md). Use a fictional organization. Complete first-time setup, sign in as the test administrator, restart the installed stack, and confirm the same login and organization still work. Verify required database credentials are created without recording or sharing their values. |
| JAI-WIN-002: upgrade and recovery | PLANNED | After JAI-WIN-001 passes, rehearse an upgrade and restore using disposable data; verify credentials and test records survive. |
| JAI-AI-001: local model acceptance | PLANNED | After JAI-WIN-001 passes, follow the [local AI guide](local-ai.md) to select an installed model. Verify a synthetic sales question and a cited document answer without cloud AI access. |

Record Windows and Docker versions, candidate SHA, pass/fail per check, and sanitized evidence. Do not treat the hosted CI result as a substitute for JAI-WIN-001. No production setup or real company records are required for this step.


### Lifecycle maintenance — 2026-12-25

| ID | Severity | Status | Evidence, remediation and acceptance |
|---|---|---|---|
| JAI-OPS-UPD-001 | High | FIXED—UNVERIFIED | install no longer deletes pre-existing non-Git directory, force-resets existing checkout or automatically removes existing checkout after fetch failure; checks clean trusted main and exact fast-forward target. update validates native command results and Compose config/rebuild, checks main/clean/ancestry, and healthcheck fails if deployment absent; bootstrap checks WSL/Compose status. Acceptance: CI parser/Compose and clean Windows staging rerun, failed fetch and dirty/diverged scenarios preserve config and DB, health passes, backup and rollback rehearsal. JAI-WIN-001 remains OPEN, uninstall/selfheal and service migrations require separate qualification. |

Source-level review; no production host changes or real-data operations. Reviewer: automated maintenance; Windows lifecycle qualification remains open until objective runtime evidence.

JAI-OPS-UPD-001 follow-up: self-heal now rejects dirty/untrusted/diverged source and does not use archive overwrites after a failed Git update; diagnostics may continue on installed code. Uninstall stops before deleting local configuration if Docker cleanup fails or Docker is unavailable with a Compose deployment present. Runtime validation still pending; shared service restart and explicit destructive uninstall require owner-controlled staging.

### JAI-AI-001A — malformed local runtime response handling (2027-01-01)

Existing Stage 1 local AI status and JAI-AI-001 acceptance, [local AI design](local-ai.md). A successful HTTP response with invalid JSON/non-object content, or an invalid model inventory, could previously produce an unhandled exception or falsely report a healthy runtime. The API now returns its existing safe unavailable state; valid empty inventory, exact tags and legacy name/model keys are preserved. No chat tooling, authorization, tenant queries, database schema or model selection changes. Source `8eabf930cd87e3e20628163d87d491d9db1936eb`; [JAI Validation 53091749600](https://github.com/binesheb/jai/actions/runs/53091749600) passed 43 API contract tests including 13 new synthetic cases, dependency audit, Bandit, syntax, disposable PostgreSQL migrations and one integration smoke test, Nginx configuration and web readiness. [JAI CI 53091749636](https://github.com/binesheb/jai/actions/runs/53091749636) passed. No real tenant data, external model calls, production deployment or release. JAI-AI-001 hardware/model acceptance and Windows installation/recovery remain open.
