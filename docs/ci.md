# Continuous Integration and Security Quality Gates

## Architecture

GitHub Actions runs the CI workflow defined in
`.github/workflows/ci.yml` on ephemeral GitHub-hosted Ubuntu runners.

The workflow is triggered by pull requests targeting `main`,
pushes to `main`, and manual execution.

Four independent jobs run in parallel:

| Job | Purpose |
| --- | --- |
| Application tests | Unit, API and PostgreSQL integration tests |
| Gitleaks | Secret detection in Git history |
| Semgrep | Static application security testing |
| Trivy | Dependency vulnerability scanning |

No self-hosted runner or access to the homelab network is required.

## Reproducibility

- Python 3.12 is the validated CI environment.
- Direct dependency constraints are maintained in `requirements.txt`.
- Exact resolved dependency versions are stored in `requirements.lock.txt`.
- CI verifies dependency compatibility and compares installed versions
  against the lock file.
- PostgreSQL 16.16 runs as a disposable service container.
- GitHub Actions are pinned to commit SHAs.
- Security scanner container images are pinned to OCI digests.

## Security controls

| Control | Blocking condition |
| --- | --- |
| Pytest | Test failure |
| Dependency lock verification | Installed versions differ from lock |
| Gitleaks v8.30.1 | Detected secret |
| Semgrep 1.189.0 | Finding from selected rule sets |
| Trivy 0.77.0 | HIGH or CRITICAL dependency vulnerability |

Workflow permissions are restricted to repository read access.
Checkout credentials are not persisted.

Gitleaks scans the fetched Git history using redacted output.
Semgrep scans application and migration source files using
the Python and security-audit community rule sets.
Trivy scans the exact locked dependency versions.

## Branch protection

The `main-quality-gates` ruleset protects the default branch.

- Pull requests are required.
- All four CI jobs must pass.
- Branches must be up to date before merging.
- Force pushes and branch deletion are blocked.
- No bypass actors are configured.
- External review is not mandatory for this single-maintainer project.

## Validation

Validation performed on 2026-12-25:

### Positive scenario

- Application tests and PostgreSQL integration passed.
- Dependency lock verification passed.
- Gitleaks scanned five commits with no detected secrets.
- Semgrep scanned 12 files using 200 applicable rules with no findings.
- Trivy detected no HIGH or CRITICAL dependency vulnerabilities.

### Negative scenario

Commit `a18c93c` introduced two temporary validation fixtures:

- An intentionally failing unit test.
- An unused Python function containing an unsafe `eval()` call.

Pytest and Semgrep both failed, while Gitleaks and Trivy passed.
GitHub blocked the pull request merge.

Commit `f8c4d5a` reverted both validation fixtures.

## Current limitations

- Scanner rule sets and vulnerability databases evolve over time.
- Passing security scans does not prove the absence of vulnerabilities.
- Trivy license detection is outside the current scanning scope.
- The Starlette/httpx test client deprecation warning remains documented.
- Dependency integrity hashes are not yet enforced.
- Container image scanning and SBOM generation are planned for S03.
- Dynamic application security testing is a future extension.
