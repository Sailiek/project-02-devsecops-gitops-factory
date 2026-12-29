# Kubernetes foundation and staging deployment (P02-S04)

## Architecture and scope

The reference cluster runs on a dedicated Debian 13 KVM/libvirt guest on the 32 GB workstation: 4 vCPU, 6 GiB RAM, 50 GiB thin-allocated QCOW2 disk, private NAT network and stable DHCP reservation. The Project 01 Proxmox node had only 3.2 GiB available with OPNsense running, so hosting K3s there would leave insufficient headroom. Project 02 remains independent of the hypervisor; controlled integration with Project 01 is a later task.

The existing workstation firewalls remain in place. A separate forward-filtering table allows guest web traffic and NTP through the uplink, blocks private-network destinations, and leaves workstation traffic and the original P01 protections unchanged. Host administration uses a dedicated SSH key; no public Kubernetes endpoint or physical-network port forward is configured. The VM does not autostart.

K3s v1.37.4+k3s1 uses its integrated containerd, the single-server SQLite datastore, CoreDNS, Metrics Server and local-path provisioner. The binary was checked against the release SHA256 list; its install script came from the corresponding release tag, not independently signature-verified. Traefik and ServiceLB are disabled. The admin kubeconfig is mode 0600; Secrets encryption at rest is enabled.

~~~text
Git repository / S03 approved image digest
                    |
          chess-staging namespace
                    |
            ConfigMap + Secret
                    |
Migration Job --> PostgreSQL StatefulSet --> 5 GiB RWO PVC
                    ^
                    |
             API Deployment --> ClusterIP Service
~~~

The [staging manifests](../k8s/staging/) reference the approved S03 GHCR digest and the PostgreSQL 16.16 image digest. No image was rebuilt. The S03 image vulnerability exceptions still apply until their documented expiry; a digest is not a vulnerability guarantee.

## Deployment sequence

Prerequisites: compatible Kubernetes, access to pinned images, a working local-path StorageClass (or a deliberate storage adaptation), and operator permissions. Commands below assume the reference K3s VM; elsewhere use the configured kubectl context.

From the copied staging directory:

~~~bash
sudo k3s kubectl apply -f 00-namespace.yaml

# Create the external Secret from a private operator-controlled file.
sudo k3s kubectl -n chess-staging create secret generic chess-db-secret \
  --from-env-file=/secure/operator-controlled/path/chess-staging.env

sudo k3s kubectl apply --dry-run=server -f .
sudo k3s kubectl apply -f 10-config.yaml -f 20-postgres.yaml
sudo k3s kubectl -n chess-staging rollout status statefulset/postgres --timeout=240s

sudo k3s kubectl apply -f 30-migrate.yaml
sudo k3s kubectl -n chess-staging wait --for=condition=complete \
  job/chess-db-migrate --timeout=300s
sudo k3s kubectl -n chess-staging logs job/chess-db-migrate -c migrate

# Deploy only after the migration Job succeeds.
sudo k3s kubectl apply -f 40-api.yaml
sudo k3s kubectl -n chess-staging rollout status deployment/chess-api --timeout=240s
~~~

The external DB Secret requires POSTGRES_PASSWORD, CHESS_MIGRATOR_PASSWORD, CHESS_APP_PASSWORD, MIGRATION_DATABASE_URL and DATABASE_URL. Generate independent random passwords (URL-safe hex is convenient). SQLAlchemy URLs use postgresql+psycopg, the respective role name, host postgres, port 5432 and database chess_openings. The reference operator keeps a mode-0600 file outside Git and streams it over SSH into kubectl without displaying credentials. Initialization runs only against an empty data directory: do not regenerate credentials for an existing PVC without coordinated SQL password rotation.

The database init ConfigMap creates the non-superuser migration owner and application role. The API receives the application URL only; the migration containers receive the migration URL. Future tables and sequences created by the migration role receive application DML/sequence grants. These are broader than per-table read-only grants; further least-privilege refinement belongs to S06. The API init container reads the expected Alembic heads from its own image and waits for matching DB revisions. This complements, not replaces, the ordered migration Job completion check.

The namespace enforces Pod Security restricted. All application containers are non-root (PostgreSQL UID/GID 999, API 10001), drop capabilities, use RuntimeDefault seccomp, disable privilege escalation and service account token mounting, and use read-only root filesystems with specific writable mounts.

## Observed validation — 29 December 2026

| Check | Result |
|---|---|
| K3s node | Ready, v1.37.4+k3s1, containerd 2.3.8-k3s1 |
| System pods | CoreDNS, local-path provisioner and Metrics Server Running; gateway API CRD installer Completed |
| Secret encryption | Enabled, server hashes match |
| Server dry-run | All eight resources accepted |
| PostgreSQL | StatefulSet 1/1 Ready, 5 GiB PVC Bound, headless internal service |
| DB privileges | postgres is superuser; chess_migrator and chess_app have no superuser, createdb or createrole privileges |
| Migration | Job Complete 1/1, upgrade to 0001_create_games |
| API rollout | 1/1 Ready, ClusterIP only, no external IP |
| Healthy API | /health/live and /health/ready HTTP 200 |
| Synthetic import | 4 imported, 0 duplicates, 4 skipped, including deliberately malformed fixture entries |
| Repeat import | 0 imported, 4 duplicates, 4 skipped; SELECT count(*) returned 4 |
| DB outage | StatefulSet scaled to zero; API readiness false, direct pod /health/live 200 and /health/ready 503 |
| Recovery | StatefulSet restored to 1; Deployment available, API pod 0 restarts and same PVC still Bound; four games retained |

For the synthetic test, copy tests/fixtures/synthetic_games.pgn to the operator's deployment environment, then stream it into the API container's writable tmp volume:

~~~bash
sudo k3s kubectl -n chess-staging exec -i deployment/chess-api -c api -- \
  sh -c 'cat > /tmp/synthetic_games.pgn' < /path/to/synthetic_games.pgn

sudo k3s kubectl -n chess-staging exec deployment/chess-api -c api -- \
  python -m app.importer --pgn /tmp/synthetic_games.pgn \
  --from-date 1900-01-01 --to-date 2100-01-01
~~~

Repeat the import to demonstrate deduplication. Use the ConfigMap's synthetic account; no personal Chess.com account or data is committed. A personal deployment may use separate configuration and storage.

From the K3s node, resolve the Service's ClusterIP and query the health endpoints. During an outage, use the pod-local endpoint (e.g. kubectl exec), because Kubernetes excludes unready endpoints from Service traffic. To reproduce the controlled outage, scale only the test PostgreSQL StatefulSet to 0; always restore it to 1 and wait for both workloads to recover. Verify the count before and after. Never delete the PVC for this test.

## Limits and next step

- Single node, not HA and not production-certified. A stateful DB survives pod recreation, not node/disk loss; backups and recovery are separate work.
- local-path is node-local and its default reclaim policy is Delete. A 5 GiB request is not a guarantee of filesystem quota enforcement.
- Secrets are encrypted in the Kubernetes datastore, not inaccessible to authorized cluster administrators or workloads receiving them. The operator's local credentials file is plaintext and must remain protected.
- Host isolation and namespace Pod Security are in place, but dedicated pod-level NetworkPolicies, RBAC refinement and further application permissions tests are planned for S06. No claim is made of complete intra-cluster traffic isolation.
- Staging alone is deployed. S05 introduces Kustomize/Argo CD, a simulated production environment, promotion of the same image digest and recovery/rollback procedures. Migration orchestration must be adapted for GitOps rather than repeatedly running an immutable completed Job.
