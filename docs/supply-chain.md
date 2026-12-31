# Container Build and Software Supply Chain

## Architecture

Application tests, secret scanning, SAST and SCA must
succeed before the container build starts.

The image is built once, tested, scanned with Trivy,
and inventoried with Syft using CycloneDX JSON.

The validated image archive is transferred to a
separate publication job, which verifies its checksum
and image ID before publishing it to GHCR.

Only pushes to main can trigger publication.

## Container security

- Python 3.12 on Debian 13 slim, pinned by digest.
- Runtime dependencies constrained by the dependency lockfile.
- Non-root execution using UID/GID 10001.
- Restricted build context through .dockerignore.
- Database migrations executed independently.
- OCI source, version and revision labels.

## Vulnerability policy

All CRITICAL findings and non-exempt HIGH findings
block publication.

Temporary exceptions are restricted to specific CVEs,
package names and installed versions without available
fixes. Exceptions expire on January 15, 2027.

The exceptions apply only to the isolated homelab.
Full vulnerability reports remain available in CI.

## Validation results — 2026-12-29

- Debian 12: 89 HIGH/CRITICAL findings.
- Debian 13: 53 HIGH findings, 16 unique CVEs,
  no CRITICAL findings and no available fixes.
- Reduction: 40.4%.
- Vulnerable image: CI security gate rejected delivery.
- Validated image: successful build and GHCR publication.
- CI run #10: all six jobs succeeded in 1m59s.
- Published image retrieved and executed by digest.
- Anonymous registry pull validated.
- Non-root execution verified.
- Liveness, readiness, version and openings: HTTP 200.
- Database outage: liveness 200, readiness 503.
- Database recovery: readiness returned to 200.

## First validated registry artifact

Commit:

2becedd0f1a23686d39888672edecfd1a55ed249

Image:

ghcr.io/sailiek/project-02-devsecops-gitops-factory@sha256:3cea07f701547097fc2ce75edda0965b1f707d436279558e01ac9d21624176fb

## Limitations

- Single-platform linux/amd64 build.
- Artifact signing and signed provenance remain future work.
- No claim of absence of vulnerabilities.
- Public GHCR access is a laboratory simplification.
- Private registries require dedicated pull authentication
  and least-privilege permissions.

## Vulnerability reassessment — 2026-12-31

Before the v1.0.0 release, the deployed baseline image was rescanned using the pinned Trivy version and current vulnerability data.

- Initial result: 53 temporarily accepted findings and one blocking HIGH vulnerability (CVE-2026-159452).
- Debian Trixie had no available fix for the affected libsqlite3-0 package.
- FTS5 was confirmed enabled, but no direct SQLite usage was identified in application or migration code. Both environments use PostgreSQL.
- A narrowly scoped exception was added after reviewing applicability, compensating controls and upstream security references.
- Final policy result: 54 temporarily accepted occurrences, zero blocking findings.

The acceptance applies only to the isolated homelab and retains the existing expiry of 2027-01-15. It does not represent remediation, proof of non-exploitability or production risk acceptance.

The severity thresholds and enforcement script remain unchanged.
