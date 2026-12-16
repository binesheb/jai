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
