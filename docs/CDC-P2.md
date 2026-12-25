# Project 02 — DevSecOps & GitOps Factory

**Requirements Specification — v1.0**  
Date: December 21, 2026  
Author: Ilias El Khlifi  
Status: Initial scope baseline; implementation pending.

## 1. Context and Purpose

Build a complete, secure, reproducible, and operable software delivery chain, from source code to a running application on Kubernetes.

The project aims to demonstrate complementary skills in DevOps, DevSecOps, Cloud Engineering, Platform Engineering, and Site Reliability Engineering (SRE). Its initial milestone is a working, demonstrable MVP suitable for an engineering portfolio.

The purpose is twofold:

- Demonstrate the ability to design, implement, and validate a realistic software delivery chain.
- Develop a transferable understanding of its mechanisms, risks, and trade-offs, beyond the specific tools selected.

The project is **independent** of Project 01 (Hybrid Landing Zone). The existing homelab is a reference deployment environment, not a mandatory prerequisite. Other compatible Linux/Kubernetes infrastructures must be able to host the project.

## 2. Principles and Priorities

- **P0 — MVP:** A coherent, demonstrable, documented, and publishable baseline containing the features essential to the project's value.
- **P1 — Enhancements:** Relevant improvements to implement as early as possible when time, resources, and understanding allow.
- **P2 — Future extensions:** More costly or specialized capabilities to introduce when their value justifies the effort.

These priorities are not a ceiling. Useful and feasible improvements must not be deliberately postponed merely to preserve a roadmap. Decisions are based on technical value, effort, risk, and delivery constraints. Remaining extensions must be documented along with their rationale and limitations.

Guiding principles: automation, least privilege, version-controlled configuration, portability, defense in depth, separation of responsibilities, failure handling, and measurable outcomes. Laboratory-specific simplifications must be made explicit.

## 3. Reference Application — Chess Opening API

A lightweight chess opening application, independent of the personal Chess Opening Coach project. Its purpose is to provide a credible software delivery use case rather than become a substantial application development project in its own right.

### P0 — Features

- FastAPI REST API with PostgreSQL persistence.
- PGN import of the user's own games, covering an initial configurable period of three months. Use an official platform export/API or a local PGN file rather than HTML scraping.
- Build and query an opening tree from the initial moves of imported games, including move frequencies and aggregated results when available.
- Repeatable imports without duplicate games, input validation, and error handling.
- Environment-specific configuration, version-controlled database schema migrations, liveness and readiness endpoints, and deployed version identification.
- Structured logging and unit/integration tests.
- A small, publishable synthetic test dataset. Real personal data is neither required to run CI nor committed to the repository.

No frontend, multi-user platform, or complete analysis engine is required for P0. Active application development effort should remain limited, ideally 30–60 minutes for the initial baseline with Codex assistance. If necessary, reduce nonessential application features while retaining the operational requirements.

### P1 — Stockfish Service

Add an independent analysis service with a minimal API exposing chess position evaluation. Limit engine threads and analysis time/depth, and control CPU and memory consumption. Generate concurrent requests and measure scaling through the Horizontal Pod Autoscaler (HPA). The service may be included in the MVP if the required effort remains reasonable.

### P2 — Asynchronous Processing

Periodic imports, task queues, Stockfish workers, retry and failed-job handling, and autoscaling based on queue metrics. CI tests must not depend on external APIs.

## 4. Logical Architecture

```mermaid
flowchart TD
    DEV[Developer] --> APP[GitHub application repository]
    APP --> CI[CI pipeline and DevSecOps checks]
    CI --> REG[OCI registry - versioned artifact]
    CI --> PROM[Promotion proposal]
    PROM --> GITOPS[GitOps repository - desired state]
    GITOPS --> ARGO[Argo CD]
    ARGO --> STG[Staging]
    ARGO --> PROD[Simulated production]
    REG --> STG
    REG --> PROD
```

Two separate Git repositories are planned:

1. **Application:** Source code, dependencies, tests, Dockerfile, and CI workflows.
2. **GitOps:** Kubernetes manifests, staging and production overlays, Argo CD configuration, and promotion procedures.

CI builds the artifact; Argo CD reconciles the cluster with the version-controlled desired state. CI does not require Kubernetes administrator privileges or direct cluster access. The same image digest must be promoted from staging to production without rebuilding it. Promotion mechanisms must work independently of the hypervisor.

## 5. Reference Technology Stack

| Domain | Initial choice |
|---|---|
| Source control | GitHub, Git |
| Application | Python, FastAPI, PostgreSQL, pytest |
| CI and runners | GitHub Actions, GitHub-hosted runners |
| Build | Docker/BuildKit, OCI images |
| Registry | GitHub Container Registry (GHCR) |
| Secret detection | Gitleaks |
| SAST | Semgrep |
| Dependency and image vulnerability scanning | Trivy |
| SBOM | Syft (SPDX or CycloneDX format) |
| Orchestration | Kubernetes, K3s distribution |
| Manifests | Kustomize |
| CD / GitOps | Argo CD |
| Metrics and autoscaling | Metrics Server, HPA |
| Reference infrastructure | Linux, Proxmox/OPNsense or Mint/KVM VMs; Terraform and Ansible where appropriate |

Technology choices may be revised if an alternative provides equivalent capabilities at lower cost or risk. Versions will be selected and pinned at the start of technical implementation. Generic mechanisms must be distinguished from tool-specific implementations.

## 6. P0 Requirements and Acceptance Criteria

| ID | Requirement | Expected evidence |
|---|---|---|
| F01 | Testable and portable application | Successful PGN import, queryable opening tree, passing unit and PostgreSQL integration tests, documented startup |
| F02 | Reproducible Git and CI workflow | Pull requests trigger checks; successful and failed runs demonstrated; controlled merges where supported by the Git platform |
| F03 | Security controls | SAST, SCA, secret detection, and image scanning; a deliberately non-compliant test case blocks delivery under a documented policy |
| F04 | Build and software supply chain | Minimal image running as a non-root user where possible, traceable tag, immutable digest, exported SBOM, verifiable link between commit and artifact |
| F05 | Artifact publication | Image published only after CI validation, restricted permissions, demonstrated retrieval from the registry |
| F06 | GitOps | Argo CD synchronizes desired state; deliberate drift is detected and corrected or explicitly resynchronized according to policy |
| F07 | Staging followed by production | Two distinct environments, staging validation, controlled promotion of the same digest through Git, separate data and configuration |
| F08 | Kubernetes security | Least-privilege service accounts and RBAC, no plaintext secrets in Git, verified NetworkPolicies, resource requests/limits, and pod security rules |
| F09 | Resilience | Working probes, detectable failed release, recovery by reverting to a valid Git state, migration compatibility verified |
| F10 | Scalability | API or analysis-service HPA, measured load and observed scale-up followed by scale-down to the minimum, documented physical resource limits |
| F11 | Operations and SRE | Accessible logs, CPU/memory metrics and HTTP measurements, documented laboratory SLI/SLO targets, load testing and observed behavior |
| F12 | Reproducibility and portfolio quality | Deployment, testing and troubleshooting procedures, evidence, diagrams and limitations; no mandatory dependency on Project 01 |

### CI Security and Governance

- Run fast checks and tests on pull requests without exposing publication secrets to unapproved code.
- Restrict publication to authorized delivery workflows with minimum required permissions.
- Pin actions and dependencies appropriately; separate access to the registry and GitOps repository.
- Define vulnerability thresholds explicitly (for example, fixable critical vulnerabilities, with high-severity findings handled according to policy). Justify exceptions and limit their duration. A successful scan must never be treated as proof that no vulnerabilities exist.
- Inject secrets through a documented procedure independent of public manifests. Control access through RBAC. Do not expose secrets or personal data in logs, Git, or artifacts.
- Artifact signing and verifiable attestations are P1 enhancements, to be included in the MVP if straightforward to implement.

### Delivery Strategy

- **Staging:** Deploy a CI-validated image, then execute smoke and integration tests.
- **Simulated production:** Explicitly promote the same digest after staging validation through an approved desired-state change.
- **Rollback:** Restore the previous version in Git and allow Argo CD to reconcile. Check dependency and database compatibility. Application rollback does not imply data rollback.
- **HPA:** Explicitly define how the replicas field is managed to avoid conflicts between the autoscaler and GitOps reconciliation.
- Apply approval and branch protection policies according to the features supported by the Git platform.

### Operations and SRE

Define a reproducible testing scenario with measurable laboratory targets, such as HTTP request success rate and p95 latency. Establish thresholds after an initial benchmark on the available hardware and retain them for comparing subsequent releases. Observe replica counts, errors, logs, resource consumption, and saturation. Distinguish point-in-time measurements from production SLOs assessed over an extended period; no real-world availability guarantee is claimed.

## 7. Infrastructure and Environments

### P0 Baseline

- An initial single-node K3s cluster with separate staging and simulated production namespaces, or two clusters if deployment proves reasonably straightforward from the outset.
- Isolation through RBAC, NetworkPolicies, and quotas where applicable; separate databases, credentials, and volumes.
- Hosted CI and registry services to avoid overloading the Proxmox server.
- Deployment accessible only to authorized users and machines, without unnecessary Internet exposure.

### Available Resources

- Proxmox host: HP ProBook, 7.6 GiB usable RAM, with OPNsense allocated 3 GiB.
- Linux Mint workstation: HP ZBook, 32 GB RAM, able to host temporary or complementary KVM/libvirt VMs without compromising daily use.

Exact allocations must be validated through measurement. A 3 GiB K3s VM is an initial hypothesis, not a capacity guarantee. Unnecessary Project 01 workloads may be stopped, and some laboratory components may be hosted on Mint. Set resource limits and back up relevant data before infrastructure changes.

Existing Proxmox Terraform configuration can provision reference VMs. KVM/libvirt provisioning on Mint requires adaptation, while cloud-init and Ansible are largely reusable. Verify that Project 01's network hardening is compatible with Kubernetes communication requirements before applying it to new workloads. Do not modify Project 01 without an explicit decision.

### P1 — Enhanced Architecture

- Separate staging and production into two clusters, ideally across both physical hosts if connectivity and resources allow. Argo CD can manage both targets through dedicated access credentials.
- Add a worker to a cluster to study scheduling and node failure, independently of the multicluster objective.
- Examine persistence and volume behavior during node failure. Do not claim high availability without suitable storage and control-plane architecture.

Document the single-node/multi-node and namespace/cluster decisions. An application environment must not be confused with a physical server or a Kubernetes node.

## 8. Enhancement Roadmap

| Priority | Extension | Engineering value |
|---|---|---|
| P1 | Stockfish and analysis-specific HPA | Scaling a CPU-intensive service |
| P1 | Secure self-hosted OCI registry (Distribution or Harbor, depending on resources) | TLS, identity, storage, artifact management and portability |
| P1 | Artifact signatures and provenance attestations, admission-time verification if feasible | Software supply chain security |
| P1 | Separate staging/production clusters and/or an additional worker, depending on the objective | Isolation, scheduling and resilience |
| P1 | Prometheus/Grafana monitoring and alerting, expanded SLOs and runbooks | SRE, operations and troubleshooting |
| P1 | Temporary kubeadm exercise | Kubernetes components and distribution differences |
| P2 | Self-hosted Git platform and isolated runners | Platform administration and internal CI |
| P2 | Asynchronous Stockfish jobs and queue-based autoscaling | Event-driven architectures |
| P2 | Advanced secrets management and admission policies | Platform governance |
| P2 | Reusable multi-environment GitOps, templates and self-service workflows | Platform Engineering |
| P2 | HA, extended backup/restore, chaos testing and managed Kubernetes on Azure/AKS | Cloud, resilience and operations |

This list is neither exhaustive nor a delivery commitment. Each extension will be reassessed according to its engineering value and implementation constraints. An internal registry must not require uncontrolled Internet exposure of the homelab or a persistent, non-isolated runner connected to a public repository.

## 9. Working Method

Work in two-hour sessions with bounded, verifiable objectives. Suggested allocation, adjustable as needed:

1. Understand the problem and select an approach (15 min).
2. Implement (75 min).
3. Test, troubleshoot, and validate (15 min).
4. Document, update the backlog, and commit (15 min).

Codex assists with repetitive code, tests, configuration, and audits. The project author retains responsibility for architectural decisions, operational validation, evidence verification, and understanding the underlying concepts. No component should be introduced without understanding the problem it solves, its communication mechanisms, and how failures can be detected.

Where relevant, each session produces a learning backlog file containing concepts, specific files/commands to review, questions, practical exercises, and mastery criteria. Implementation details may be deferred, but essential decisions and risks may not. Learning reviews take place in dedicated sessions.

Initial proposed sequence (not a guaranteed delivery schedule):

| Session | Objective |
|---|---|
| S00 | Project scoping and requirements specification |
| S01 | Repositories, Codex setup, application bootstrap and tests |
| S02 | CI, quality and security checks |
| S03 | Build, scanning, SBOM, registry and traceability |
| S04 | Kubernetes, initial deployment, persistence and configuration |
| S05 | GitOps, staging, promotion to production and rollback |
| S06 | Kubernetes security, validation and troubleshooting |
| S07 | HPA, load testing, observability and resilience |
| S08+ | Audit, documentation, release and enhancements as time permits |

Actual scheduling is managed separately from the technical specification.

## 10. Deliverables and Definition of Done

- Publishable application and GitOps repositories, free of secrets and private data.
- Operational CI, identifiable OCI artifacts, SBOM, security reports and control evidence.
- Reproducible deployments, architecture and installation procedures independent of Project 01.
- Positive and negative validation scenarios with actually observed results.
- Architecture, security, operations, troubleshooting/rollback documentation, and laboratory-to-production trade-offs.
- A learning backlog separate from the functional backlog, with session records retained.
- Portfolio-oriented README, diagrams, reproducible demonstration, and a v1.0.0 release once the P0 baseline has been validated.

The MVP is complete only after the P0 requirements have been verified or an explicitly approved, justified scope change has been made. Unimplemented items must be identified rather than presenting a target architecture as an actual implementation.

This v1.0 requirements specification establishes the initial project baseline; it does not imply that the software is already at v1.0.0. Later decisions may be recorded in Architecture Decision Records (ADRs) or subsequent specification revisions.

## 11. Technical References

- Kubernetes: https://kubernetes.io/docs/
- Horizontal Pod Autoscaling: https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/
- Kubernetes isolation: https://kubernetes.io/docs/concepts/security/multi-tenancy/
- K3s: https://docs.k3s.io/
- Argo CD: https://argo-cd.readthedocs.io/
- CI image publishing: https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images
- Chess.com PGN export: https://support.chess.com/en/articles/8705305-how-do-i-get-a-pgn-of-my-game
- Lichess API: https://lichess.org/api
- CNCF Distribution: https://distribution.github.io/distribution/
