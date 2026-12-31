# DevSecOps & GitOps Factory

A small FastAPI and PostgreSQL reference application. It imports dated games from a local PGN file, stores games idempotently, and reports next-move frequencies with aggregated results.

## Project overview

This project implements a secure software delivery lifecycle, combining automated testing, DevSecOps quality gates, container supply-chain controls and Kubernetes GitOps delivery.

The reference workload is a Chess Opening API built with FastAPI, SQLAlchemy and PostgreSQL. The application is intentionally small so that the project focuses on secure and reproducible delivery rather than application complexity.

## Delivery architecture

```mermaid
flowchart TD
    PR[Application pull request] --> CI[GitHub Actions quality gates]
    CI --> Tests[Unit and PostgreSQL integration tests]
    CI --> Security[Gitleaks / Semgrep / Trivy]
    CI --> Container[Container build / image scan / SBOM]
    Tests --> Main[Protected main]
    Security --> Main
    Container --> Main
    Main --> Publish[Validated build and GHCR publication]
    Publish --> Promotion[Operator-controlled digest promotion]
    Promotion --> GitOps[GitOps pull request]
    GitOps --> Argo[Argo CD]
    Argo --> Stage[Staging]
    Argo --> Prod[Simulated production - manual sync]
```

GitHub Actions does not require direct access to the Kubernetes cluster. Deployment promotion is controlled through a separate GitOps repository.

## Validated outcomes

- Reproducible application tests and PostgreSQL integration tests.
- Mandatory CI quality gates and a demonstrated blocked security scenario.
- Non-root OCI image, immutable digest, security reports and CycloneDX SBOM.
- Restricted registry publication following CI validation.
- GitOps self-healing, environment promotion and rollback.
- Kubernetes workload hardening, network isolation and PostgreSQL least privilege.
- Failed deployment detection and Git-based recovery.
- 29,065 successful HTTP requests during a laboratory benchmark, with autoscaling from one to three replicas and back to one.

## Repository responsibilities

| Repository | Responsibility |
|---|---|
| This repository | Application, tests, CI, container supply chain |
| [GitOps repository](https://github.com/Sailiek/project-02-gitops) | Operational Kubernetes manifests, Argo CD, deployment runbooks, benchmark and recovery evidence |

## Project documentation

- [Requirements and acceptance criteria](docs/CDC-P2.md)
- [Final requirements validation](docs/acceptance.md)
- [Continuous integration](docs/ci.md)
- [Container supply-chain security](docs/supply-chain.md)
- [Initial Kubernetes foundation](docs/kubernetes.md)
- [Operational GitOps deployment](https://github.com/Sailiek/project-02-gitops)

## Laboratory scope

The deployment uses a single-node K3s cluster with simulated production, synthetic data and local persistent storage. Results are laboratory observations, not production capacity or availability guarantees.

The security policy includes time-limited exceptions for known unfixed operating-system vulnerabilities. Passing the policy does not imply a vulnerability-free image.

## Local setup

Use Python 3.12 (validated in CI) and install the locked Python dependencies in your own environment:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt -r requirements.lock.txt
```

Set `DATABASE_URL` to a PostgreSQL database, then apply the schema and import a PGN:

```sh
export DATABASE_URL='postgresql+psycopg://user:password@localhost:5432/chess_openings'
export CHESS_USERNAME=syntheticcoach
alembic upgrade head
python -m app.importer --pgn tests/fixtures/synthetic_games.pgn --from-date 2026-10-01 --to-date 2026-10-08
uvicorn app.main:app
```

Set `CHESS_USERNAME` to the one account represented by the collection. The importer compares the White and Black PGN headers to this value without case sensitivity and only stores games involving that account. The importer defaults to the previous three calendar months through today. Pass `--from-date YYYY-MM-DD` and `--to-date YYYY-MM-DD` to select an inclusive range. `PGN_DEFAULT_PATH` sets its default local file. `APP_VERSION` and `LOG_LEVEL` control the version endpoint and structured log level.

Each stored game contains its date, moves, configured player's color, perspective result, optional time control and rating, and a deduplication key. It does not store either player's name. When a PGN `Link` header contains a Chess.com live or daily game URL, the game type and numeric game ID form the deduplication key. Other games use a SHA-256 fingerprint of date, moves, color, perspective result, and time control. The fallback can collide when two games by the configured player share those values, and it may fail to recognize the same game if its exported moves or metadata change. Chess.com IDs are only used when the expected URL form is present.

Games with malformed move records, unsupported variants, nonstandard starting positions, missing or invalid dates, unknown results, or no matching configured player are counted as skipped. python-chess is permissive and may silently ignore unrecognized PGN text, so malformed-move rejection relies on errors it reports rather than a custom strict PGN parser. Parser diagnostics are reduced to a sanitized event and error count; raw PGN lines and headers are not logged. Import summaries separately report imported, duplicate, and skipped records.

## API

- `GET /health/live` — process liveness.
- `GET /health/ready` — database readiness.
- `GET /version` — configured application version.
- `GET /openings?moves=e2e4,e7e5&color=white` — games matching a legal UCI prefix and counts for each next move, including wins, draws, and losses from the configured player's perspective. `color` may be `white` or `black`; omit it to include both colors. Omit `moves` for the root.

Errors use an `error` object with a stable `code` and human-readable `message`. Application events use structured JSON with fixed event names. Uvicorn access logs use their standard text format.

## Tests

Run the unit and API tests with `pytest`. Set `TEST_DATABASE_URL` to a dedicated disposable PostgreSQL test database (the integration test deletes data and drops the games table) to include the integration test. The tests use only the synthetic fixture in this repository.

## Continuous integration

GitHub Actions validates application tests, PostgreSQL integration, dependency reproducibility, secret detection, SAST and dependency vulnerability scanning.

All five CI validation jobs are required before merging into the protected default branch.

See [CI architecture and security quality gates](docs/ci.md) for implementation details and validation results.

## Container delivery

See [Container build and software supply chain](docs/supply-chain.md) for security controls, registry publication and validation results.

## Kubernetes and GitOps delivery

The initial Kubernetes deployment is documented in [Kubernetes foundation](docs/kubernetes.md).

The operational Kubernetes desired state is now maintained in the dedicated [GitOps repository](https://github.com/Sailiek/project-02-gitops).

Argo CD manages staging and simulated production using Kustomize, immutable image digests, controlled promotion and Git-based rollback.
