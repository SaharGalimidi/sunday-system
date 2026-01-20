# Sunday System

A Kubernetes-based groceries tracker with self-healing pods using a custom Kubernetes operator.

## Features

- **REST API**: FastAPI-based groceries tracking with SQLite persistence
- **Self-Healing Pods**: Custom EtherealPod CRD with Kopf-based operator for automatic pod recovery
- **Security**: Non-root containers with security contexts
- **Persistence**: PersistentVolumeClaim for data persistence across pod restarts
- **CI/CD**: GitHub Actions for testing, building, and deployment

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

### Run Locally

```bash
cd sunday-app
pip install -r requirements.txt
uvicorn app:app --reload
# API at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

### Run with Docker

```bash
docker build -t sunday-app:latest ./sunday-app
docker run -p 8000:8000 -v sunday-data:/app/data sunday-app:latest
```

### Test the API

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/write -H "Content-Type: application/json" -d '{"product_name":"milk","amount":5}'
curl "http://localhost:8000/get_product_amount?product_name=milk"
curl -X DELETE "http://localhost:8000/delete_product?product_name=milk"
```

### Run Tests

```bash
cd sunday-app
pip install pytest pytest-cov
pytest tests/ -v --cov=.
```

---

## Kubernetes Deployment

```bash
# Build images (minikube)
eval $(minikube docker-env)
docker build -t local/sunday-app:latest ./sunday-app
docker build -t local/etherealpod-operator:latest ./operator

# Deploy
helm install sunday-system ./helm -n sunday-system --create-namespace

# Verify
kubectl get pods -n sunday-system
kubectl get etherealpods -n sunday-system

# Test self-healing
kubectl delete pod sunday-app-pod -n sunday-system  # Watch it recreate

# Cleanup
helm uninstall sunday-system -n sunday-system
```

## License

MIT
