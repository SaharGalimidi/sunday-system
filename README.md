# Sunday System

A Kubernetes-based groceries tracker with self-healing pods using a custom Kubernetes operator.

## Features

- **REST API**: FastAPI-based groceries tracking with SQLite persistence
- **Self-Healing Pods**: Custom EtherealPod CRD with Kopf-based operator for automatic pod recovery
- **Security**: Non-root containers with security contexts
- **Persistence**: PersistentVolumeClaim for data persistence across pod restarts

## Prerequisites

| Tool | Version | Installation |
|------|---------|--------------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Docker | 20.x+ | [docs.docker.com](https://docs.docker.com/get-docker/) |
| minikube | Latest | [minikube.sigs.k8s.io](https://minikube.sigs.k8s.io/docs/start/) |
| kubectl | 1.28+ | [kubernetes.io](https://kubernetes.io/docs/tasks/tools/) |
| Helm | 3.x+ | [helm.sh](https://helm.sh/docs/intro/install/) |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/get_product_amount?product_name=X` | Get product amount |
| POST | `/write` | Add/update product `{product_name, amount}` |
| DELETE | `/delete_product?product_name=X` | Delete product |
| GET | `/docs` | Swagger UI (interactive API documentation) |

---

## Quick Start

### Option 1: Run Locally (Python)

```bash
cd sunday-app
pip install -r requirements.txt
uvicorn app:app --reload
# API at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

### Option 2: Run with Docker

```bash
docker build -t sunday-app:latest ./sunday-app
docker run -p 8000:8000 -v sunday-data:/app/data sunday-app:latest
```

### Option 3: Deploy to Kubernetes

#### Using Docker Desktop (Windows/Mac)

```bash
# Enable Kubernetes in Docker Desktop:
# Settings → Kubernetes → Enable Kubernetes → Apply & Restart

# Build images
docker build -t local/sunday-app:latest ./sunday-app
docker build -t local/etherealpod-operator:latest ./operator

# Deploy with Helm
helm install sunday-system ./helm -n sunday-system --create-namespace

# Verify deployment
kubectl get pods -n sunday-system
kubectl get etherealpods -n sunday-system

# Access the API at http://localhost:30080

# Test self-healing (delete pod and watch it recreate)
kubectl delete pod sunday-app-pod -n sunday-system
kubectl get pods -n sunday-system -w

# Cleanup
helm uninstall sunday-system -n sunday-system
```

#### Using minikube

```bash
# Start minikube
minikube start

# Build images inside minikube
eval $(minikube docker-env)
docker build -t local/sunday-app:latest ./sunday-app
docker build -t local/etherealpod-operator:latest ./operator

# Deploy with Helm
helm install sunday-system ./helm -n sunday-system --create-namespace

# Verify deployment
kubectl get pods -n sunday-system
kubectl get etherealpods -n sunday-system

# Access the API
minikube service sunday-app -n sunday-system --url

# Test self-healing (delete pod and watch it recreate)
kubectl delete pod sunday-app-pod -n sunday-system
kubectl get pods -n sunday-system -w

# Cleanup
helm uninstall sunday-system -n sunday-system
minikube stop
```

---

## Test the API

```bash
# Health check
curl http://localhost:8000/health

# Add a product
curl -X POST http://localhost:8000/write \
  -H "Content-Type: application/json" \
  -d '{"product_name":"milk","amount":5}'

# Get product amount
curl "http://localhost:8000/get_product_amount?product_name=milk"

# Delete product
curl -X DELETE "http://localhost:8000/delete_product?product_name=milk"
```

---

## Run Tests

```bash
cd sunday-app
pip install pytest pytest-cov
pytest tests/ -v --cov=.
```

---

## Troubleshooting

```bash
# Check pod status
kubectl get pods -n sunday-system

# View pod details
kubectl describe pod <pod-name> -n sunday-system

# View pod logs
kubectl logs <pod-name> -n sunday-system

# Check operator logs
kubectl logs -l app=etherealpod-operator -n sunday-system

# Check EtherealPod status
kubectl get etherealpods -n sunday-system -o yaml
```

---

## License

MIT
