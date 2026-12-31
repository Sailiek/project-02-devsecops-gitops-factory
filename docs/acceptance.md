# P0 Requirements Validation

Assessment date: 2026-12-31.

This document maps the requirements defined in CDC-P2 v1.0 to observed validation evidence. Acceptance applies to the isolated laboratory baseline, not a production-ready platform.

## Acceptance matrix

| ID | Status | Implementation and evidence |
|---|---|---|
| F01 | Validated | FastAPI application, idempotent PGN import, opening queries, unit and PostgreSQL integration tests. |
| F02 | Validated | Pull-request CI, successful and failed runs, protected main branches in both repositories. Five mandatory application CI jobs. |
| F03 | Validated | Secret detection, SAST, SCA and image scanning. Deliberately non-compliant cases blocked by security controls. |
| F04 | Validated | Non-root application image, immutable digest, CycloneDX SBOM, commit labels and image traceability. |
| F05 | Validated | Conditional GHCR publication following validation; anonymous retrieval of the public baseline artifact demonstrated. |
| F06 | Validated | Argo CD adoption, drift detection and automatic self-healing in staging. |
| F07 | Validated | Separate staging and simulated production namespaces, PostgreSQL instances, PVCs and credentials; same-digest promotion through Git. |
| F08 | Validated with limits | Restricted Pod Security, workload identities, RBAC checks, NetworkPolicies, external secrets, resource limits and SQL privilege tests. |
| F09 | Validated for current schema | Dependency failure and recovery, artifact rollback, failed rollout detection, Git revert and matching Alembic revisions. |
| F10 | Validated | Staging HPA observed scaling 1 -> 3 -> 2 -> 1 during and after a measured load test. |
| F11 | Validated | Accessible logs, CPU and memory metrics, HTTP measurements, reproducible benchmark and documented laboratory SLI/SLO targets. |
| F12 | Validated by documentation and component tests | Autonomous repositories, architecture diagrams, deployment runbook, troubleshooting, evidence and known limitations. No mandatory Project 01 dependency. |

## Selected validation evidence

### Application and CI

- [Application CI and quality gates](ci.md)
- [Container supply chain](supply-chain.md)
- [Initial Kubernetes validation](kubernetes.md)
- [Successful main CI run](https://github.com/Sailiek/project-02-devsecops-gitops-factory/actions/runs/52629680648)
- [Security reassessment PR](https://github.com/Sailiek/project-02-devsecops-gitops-factory/pull/6)

On 2026-12-31, rescanning the deployed image detected a new blocking HIGH vulnerability. A narrowly scoped exception was reviewed because no Debian Trixie fix was available. The final policy result was 54 temporarily accepted occurrences and zero blocking findings, with expiry unchanged at 2027-01-15.

### GitOps and Kubernetes

- [GitOps configuration](https://github.com/Sailiek/project-02-gitops)
- [Bootstrap runbook](https://github.com/Sailiek/project-02-gitops/blob/main/docs/bootstrap.md)
- [Security validation](https://github.com/Sailiek/project-02-gitops/blob/main/docs/security.md)
- [Load and SRE evidence](https://github.com/Sailiek/project-02-gitops/blob/main/docs/observability.md)
- [Failed rollout PR](https://github.com/Sailiek/project-02-gitops/pull/7)
- [Rollback PR](https://github.com/Sailiek/project-02-gitops/pull/8)

## Measured results

| Metric | Observed result |
|---|---|
| Total successful load-test requests | 29,065 / 29,065 |
| High-load throughput | 199.64 requests/s |
| High-load p95 latency | 14.26 ms |
| HPA behavior | 1 -> 3 -> 2 -> 1 |
| Final health endpoints | 4 / 4 HTTP 200 |
| Final environment health | Both Synced and Healthy |
| Failed rollout detection | ProgressDeadlineExceeded |
| Failed rollout recovery | Successful Git revert |
| Persistent data | Four staging games and zero production games retained |

## Limitations and deferred enhancements

- Single-node K3s and local persistent storage; no HA or disaster-recovery guarantee.
- A complete reconstruction on a second empty cluster has not been tested end-to-end.
- Schema compatibility is validated for the deployed baseline, not future schema changes.
- No continuous availability measurement during rollback.
- Time-limited container vulnerability exceptions require reassessment.
- Artifact signing and verifiable provenance are deferred.
- Argo CD retains broad controller privileges; AppProject restrictions do not replace Kubernetes RBAC.
- Protected branches require pull requests but no independent reviewer in this single-contributor project.
- No long-term metrics retention, Prometheus/Grafana or production SLO claim.
- Physical integration with Project 01 is deferred to the cross-project demonstration.

The P0 baseline is accepted within these documented laboratory boundaries. Deferred enhancements are not presented as implemented functionality.
