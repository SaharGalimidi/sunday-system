"""
Pytest configuration and shared fixtures for API tests.
"""
import pytest
from fastapi.testclient import TestClient
import sys
import os
import tempfile

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up test database path before importing app
os.environ['DB_PATH'] = os.path.join(tempfile.gettempdir(), 'test_groceries.db')

from app import app
from database import init_db

@pytest.fixture(scope="session")
def test_client():
    """Create a test client for the FastAPI app (session-scoped)."""
    with TestClient(app) as client:
        yield client

@pytest.fixture
def client(test_client):
    """Alias for test_client fixture."""
    return test_client

@pytest.fixture(autouse=True)
def cleanup_test_data(client):
    """Clean up test data before and after each test."""
    # Products commonly used in tests
    test_products = [
        "TestProduct", "Apples", "Bananas", "Oranges", "Milk", "Bread",
        "IntegrationTest", "Fresh Milk", "Low-Fat-Milk"
    ]
    
    # Clean up before test
    for product in test_products:
        client.delete(f"/delete_product?product_name={product}")
    
    yield
    
    # Clean up after test
    for product in test_products:
        client.delete(f"/delete_product?product_name={product}")

@pytest.fixture
def sample_product():
    """Return sample product data for testing."""
    return {"product_name": "TestProduct", "amount": 100}

@pytest.fixture
def create_product(client):
    """Factory fixture to create products."""
    created_products = []
    
    def _create_product(product_name: str, amount: int):
        response = client.post("/write", json={
            "product_name": product_name,
            "amount": amount
        })
        if response.status_code == 200:
            created_products.append(product_name)
        return response
    
    yield _create_product
    
    # Cleanup created products
    for product in created_products:
        client.delete(f"/delete_product?product_name={product}")
