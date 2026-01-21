# Sunday System

A Kubernetes groceries tracker with self-healing pods using a custom operator.

## Features

- **REST API** - FastAPI groceries tracking with SQLite persistence
- **Self-Healing Pods** - Custom EtherealPod CRD with automatic pod recovery
- **Secure** - Non-root containers with security contexts

## Prerequisites

- **Kubernetes cluster** (Docker Desktop, Minikube, Kind, or any cloud provider)
- **kubectl** - Kubernetes CLI
- **Helm 3** - package manager

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/get_product_amount?product_name=X` | Get product amount |
| POST | `/write` | Add/update product `{product_name, amount}` |
| DELETE | `/delete_product?product_name=X` | Delete product |
| GET | `/docs` | Swagger UI |

---

## Quick Start

### Step 1: Deploy with Helm

Images are hosted on Docker Hub and will be pulled automatically.

```bash
cd sunday-system
helm install sunday-system ./helm -n sunday-system --create-namespace
```

### Step 2: Verify Deployment

```bash
kubectl get pods -n sunday-system
kubectl get etherealpods -n sunday-system
```

Expected output:
```
NAME                                    READY   STATUS    AGE
etherealpod-operator-xxxxx              1/1     Running   1m
sunday-app-pod                          1/1     Running   1m
```

### Step 3: Access the API

**Docker Desktop:**
```bash
curl http://localhost:30080/health
```

**Minikube:**
```bash
minikube service sunday-app -n sunday-system --url
# Then use the URL shown
```

**Port-forward (works everywhere):**
```bash
kubectl port-forward svc/sunday-app -n sunday-system 8080:80
curl http://localhost:8080/health
```

---

## Test the API

```bash
# Health check
curl http://localhost:30080/health

# Add a product
curl -X POST http://localhost:30080/write \
  -H "Content-Type: application/json" \
  -d '{"product_name":"apples","amount":5}'

# Get product
curl "http://localhost:30080/get_product_amount?product_name=apples"

# Delete product
curl -X DELETE "http://localhost:30080/delete_product?product_name=apples"
```

---

## Test Self-Healing

```bash
# Delete the pod
kubectl delete pod sunday-app-pod -n sunday-system

# Watch it automatically recreate
kubectl get pods -n sunday-system -w
```

The operator will detect the missing pod and recreate it automatically.

---

## Run Unit Tests

```bash
cd sunday-app
pip install -r requirements.txt
pip install pytest pytest-cov
pytest tests/ -v --cov=.
```

---

## Cleanup

```bash
helm uninstall sunday-system -n sunday-system
kubectl delete namespace sunday-system
```

---

## Troubleshooting

```bash
# Check pod status
kubectl get pods -n sunday-system

# View pod logs
kubectl logs -l app=sunday-app -n sunday-system
kubectl logs -l app=etherealpod-operator -n sunday-system

# Describe pod for events
kubectl describe pod sunday-app-pod -n sunday-system

# Check EtherealPod status
kubectl get etherealpods -n sunday-system -o yaml
```

---

## Local Development (Optional)

If you want to build and test images locally instead of using Docker Hub:

```bash
# Build images
docker build -t local/sunday-app:latest ./sunday-app
docker build -t local/etherealpod-operator:latest ./operator

# Load into cluster (Kind example)
kind load docker-image local/sunday-app:latest
kind load docker-image local/etherealpod-operator:latest

# Deploy with local images
helm install sunday-system ./helm -n sunday-system --create-namespace \
  --set image.sundayApp.repository=local/sunday-app \
  --set image.sundayApp.pullPolicy=Never \
  --set image.operator.repository=local/etherealpod-operator \
  --set image.operator.pullPolicy=Never
```

## License

MIT
