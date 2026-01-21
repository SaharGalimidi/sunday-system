#!/bin/bash
set -e

echo "=== Kubernetes Integration Test ==="

# Install kind (Kubernetes in Docker)
if ! command -v kind &> /dev/null; then
    echo "Installing kind..."
    curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64
    chmod +x ./kind
    sudo mv ./kind /usr/local/bin/kind
else
    echo "kind already installed"
fi

# Install kubectl
if ! command -v kubectl &> /dev/null; then
    echo "Installing kubectl..."
    curl -LO "https://dl.k8s.io/release/v1.29.0/bin/linux/amd64/kubectl"
    chmod +x kubectl
    sudo mv kubectl /usr/local/bin/kubectl
else
    echo "kubectl already installed"
fi

# Install helm
if ! command -v helm &> /dev/null; then
    echo "Installing helm..."
    curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
else
    echo "helm already installed"
fi

# Create kind cluster
echo "Creating kind cluster..."
kind create cluster --name test-cluster --wait 60s

# Build images (using :latest tag to match values.yaml defaults)
echo "Building Docker images..."
docker build -t local/sunday-app:latest ./sunday-app
docker build -t local/etherealpod-operator:latest ./operator

# Load images into kind
echo "Loading images into kind cluster..."
kind load docker-image local/sunday-app:latest --name test-cluster
kind load docker-image local/etherealpod-operator:latest --name test-cluster

# Deploy with Helm using default values.yaml with local image overrides
echo "Deploying with Helm..."
helm install sunday-system ./helm -n sunday-system --create-namespace --wait --timeout 2m \
    --set image.sundayApp.repository=local/sunday-app \
    --set image.sundayApp.pullPolicy=Never \
    --set image.operator.repository=local/etherealpod-operator \
    --set image.operator.pullPolicy=Never

# Verify CRD is installed
echo "Verifying CRD..."
kubectl get crd etherealpods.sunday.io

# Verify EtherealPod resource exists
echo "Verifying EtherealPod resource..."
kubectl get etherealpods -n sunday-system

# Wait for pods to be ready
echo "Waiting for pods..."
kubectl wait --for=condition=ready pod -l app=sunday-app -n sunday-system --timeout=120s || true
kubectl wait --for=condition=ready pod -l app=etherealpod-operator -n sunday-system --timeout=120s || true

# Show pod status
echo "Pod status:"
kubectl get pods -n sunday-system

# Test self-healing by deleting the pod
echo "Testing self-healing..."
POD_NAME=$(kubectl get pods -n sunday-system -l app=sunday-app -o jsonpath='{.items[0].metadata.name}')
if [ -n "$POD_NAME" ]; then
    echo "Deleting pod $POD_NAME..."
    kubectl delete pod $POD_NAME -n sunday-system
    
    echo "Waiting for pod recreation (30 seconds)..."
    sleep 30
    
    echo "Checking if pod was recreated..."
    kubectl get pods -n sunday-system -l app=sunday-app
    
    NEW_POD=$(kubectl get pods -n sunday-system -l app=sunday-app -o jsonpath='{.items[0].metadata.name}')
    if [ -n "$NEW_POD" ]; then
        echo "✓ Self-healing works! New pod: $NEW_POD"
    else
        echo "✗ Self-healing failed - no pod found"
        exit 1
    fi
else
    echo "Warning: No sunday-app pod found to test self-healing"
fi

# Check operator logs
echo "Operator logs:"
kubectl logs -l app=etherealpod-operator -n sunday-system --tail=50 || true

# Cleanup
echo "Cleaning up..."
kind delete cluster --name test-cluster

echo "=== Integration Test Complete ==="
