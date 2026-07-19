# Production Deployment & System Operations

The system can be deployed natively, in Docker containers, or inside a Kubernetes cluster behind an NGINX reverse proxy.

---

## 1. NGINX Reverse Proxy Configuration

To serve the web dashboard and API endpoints securely, route client traffic through NGINX. Configure the following directives:
*   Enforce **`client_max_body_size 25M`** to prevent uploads from failing.
*   Proxy WebSocket upgrades (`/ws/chat` and `/api/plugins/ws`) to support COM integrations and status streaming.

See complete deployment template in [nginx/nginx.conf](../nginx/nginx.conf).

---

## 2. Docker Compose Deployment

The simplest production deploy is managed via Docker Compose:

```bash
docker-compose up -d --build
```
This isolates the FastAPI application into a container, configures a named volume `cad-agent-data` mapping to `/workspace/data` to persist jobs and database across restarts, and binds to `127.0.0.1:8000`.

---

## 3. Kubernetes Orchestration

For container orchestration, deployment manifests are provided:
*   **PersistentVolumeClaim (PVC)**: Allocates persistent disk storage for database cache and uploads.
*   **Deployment**: Manages container replicas, healthchecks, and lifecycle probes.
*   **Service**: Exposes cluster-internal network access.

Apply the configurations to your namespace:
```bash
kubectl apply -f kubernetes/deployment.yaml
```
See templates in [kubernetes/deployment.yaml](../kubernetes/deployment.yaml).
