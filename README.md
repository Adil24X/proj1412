# TaskAPI: Kubernetes + Monitoring + CI/CD

A small but realistic DevOps project. A containerised Python (FastAPI) service is deployed to
Kubernetes, monitored with Prometheus and Grafana, and shipped through a GitHub Actions pipeline.

```
 git push ──▶ GitHub Actions ──▶ lint + tests ──▶ deploy to throwaway kind cluster ──▶ push image to GHCR
                                                         (smoke test /health)

 Local cluster (kind)
 ┌──────────────────────────────────────────────────────────┐
 │  default ns      TaskAPI x2 pods  ◀── scrape /metrics ──┐│
 │  monitoring ns   Prometheus (alerts) ──▶ Grafana (dashboard)│
 └──────────────────────────────────────────────────────────┘
```

## What it demonstrates

| Skill | Where |
|---|---|
| Docker (non-root, layer caching) | `app/Dockerfile` |
| Kubernetes Deployments, Services, probes, resource limits, rolling updates | `k8s/app/` |
| RBAC (least privilege) and service discovery | `k8s/monitoring/10-prometheus.yaml` |
| Observability: metrics, dashboards, alert rules | `k8s/monitoring/` |
| CI/CD with GitHub Actions | `.github/workflows/ci.yml` |
| Infrastructure as code for a local cluster | `k8s/kind-config.yaml` |

## Prerequisites (Windows)

1. **Docker Desktop** (running)
2. **kind** and **kubectl**:
   ```powershell
   winget install Kubernetes.kind
   winget install Kubernetes.kubectl
   ```
3. **Python 3.12+** (only for running tests and the load generator)

## Quick start

```powershell
# from the project root
.\scripts\setup.ps1
```

If PowerShell blocks the script: `Set-ExecutionPolicy -Scope Process Bypass`

When it finishes:

| Service | URL |
|---|---|
| TaskAPI (Swagger UI) | http://localhost:8080/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (admin / admin) |

The dashboard **TaskAPI Overview** is provisioned automatically.

## Demo walkthrough

1. **Generate traffic** and watch the Grafana panels come alive:
   ```powershell
   python scripts/load.py 120
   ```
2. **Trigger an alert.** Hammer the failing endpoint, then open Prometheus > Alerts and watch
   `HighErrorRate` go Pending, then Firing:
   ```powershell
   1..300 | ForEach-Object { curl.exe -s -o NUL http://localhost:8080/error }
   ```
3. **Self-healing.** Delete a pod and watch Kubernetes replace it:
   ```powershell
   kubectl delete pod -l app=taskapi --wait=false
   kubectl get pods -w
   ```
4. **Zero-downtime rollout.** Change `APP_VERSION` in `k8s/app/deployment.yaml`, then:
   ```powershell
   kubectl apply -f k8s/app/
   kubectl rollout status deployment/taskapi
   curl.exe http://localhost:8080/health
   ```

## Run tests locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flake8 app tests --max-line-length 100
pytest -q
```

## CI/CD pipeline

On every pull request and push to `main`:

1. **Lint & unit tests** (flake8 + pytest)
2. **Deploy smoke test**: builds the image, creates a temporary kind cluster inside the runner,
   deploys the app and monitoring stack, and checks `/health`
3. **Publish** (only on `main`): pushes the image to `ghcr.io/<your-username>/taskapi`
   tagged `latest` and with the commit SHA

To use it: create a GitHub repo, push this project, and the workflow runs automatically.

## Clean up

```powershell
.\scripts\teardown.ps1
```

## Known limitations and next steps

- **State is in memory**, so each pod has its own task list. For a real service, add PostgreSQL
  or Redis (a good next exercise: add a `StatefulSet` or use a managed database).
- Grafana credentials are demo values. Use a proper secret manager in production.
- The deployment uses a local image (`taskapi:local`). Next step: pull the GHCR image and
  template the tag with Kustomize or Helm.
- Add an Ingress controller instead of NodePorts, and Alertmanager to route alerts to Slack or email.
- Move from this local kind cluster to AWS EKS using Terraform.
