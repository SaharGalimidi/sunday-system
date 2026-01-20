"""
Tests for the /write endpoint (POST).
"""
import pytest

class TestWriteEndpoint:
    """Tests for the write product endpoint."""
    
    def test_write_new_product(self, client):
        """Should create a new product successfully."""
        response = client.post("/write", json={
            "product_name": "TestProduct",
            "amount": 10
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Product saved"
        assert data["product_name"] == "TestProduct"
        assert data["amount"] == 10
    
    def test_write_updates_existing_product(self, client, create_product):
        """Should update an existing product."""
        # Create product
        create_product("Apples", 5)
        
        # Update product
        response = client.post("/write", json={
            "product_name": "Apples",
            "amount": 15
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == 15
    
    def test_write_with_zero_amount(self, client):
        """Should accept zero as a valid amount."""
        response = client.post("/write", json={
            "product_name": "Bananas",
            "amount": 0
        })
        
        assert response.status_code == 200
        assert response.json()["amount"] == 0
    
    def test_write_with_large_amount(self, client):
        """Should accept large amounts up to the limit."""
        response = client.post("/write", json={
            "product_name": "Oranges",
            "amount": 1000000
        })
        
        assert response.status_code == 200
        assert response.json()["amount"] == 1000000
    
    def test_write_rejects_negative_amount(self, client):
        """Should reject negative amounts."""
        response = client.post("/write", json={
            "product_name": "Milk",
            "amount": -5
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_rejects_amount_over_limit(self, client):
        """Should reject amounts over 1,000,000."""
        response = client.post("/write", json={
            "product_name": "Bread",
            "amount": 1000001
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_rejects_empty_product_name(self, client):
        """Should reject empty product names."""
        response = client.post("/write", json={
            "product_name": "",
            "amount": 10
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_rejects_product_name_with_special_chars(self, client):
        """Should reject product names with special characters."""
        response = client.post("/write", json={
            "product_name": "Test@Product!",
            "amount": 10
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_accepts_product_name_with_spaces(self, client):
        """Should accept product names with spaces."""
        response = client.post("/write", json={
            "product_name": "Fresh Milk",
            "amount": 5
        })
        
        assert response.status_code == 200
    
    def test_write_accepts_product_name_with_hyphens(self, client):
        """Should accept product names with hyphens."""
        response = client.post("/write", json={
            "product_name": "Low-Fat-Milk",
            "amount": 3
        })
        
        assert response.status_code == 200
    
    def test_write_accepts_product_name_with_underscores(self, client):
        """Should accept product names with underscores."""
        response = client.post("/write", json={
            "product_name": "organic_apples",
            "amount": 8
        })
        
        assert response.status_code == 200
        # Cleanup
        client.delete("/delete_product?product_name=organic_apples")
    
    def test_write_trims_whitespace(self, client):
        """Should trim leading/trailing whitespace from product names."""
        response = client.post("/write", json={
            "product_name": "  TestProduct  ",
            "amount": 7
        })
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "TestProduct"
    
    def test_write_product_name_max_length(self, client):
        """Should accept product names up to 100 characters."""
        long_name = "A" * 100
        response = client.post("/write", json={
            "product_name": long_name,
            "amount": 1
        })
        
        assert response.status_code == 200
        
        # Cleanup
        client.delete(f"/delete_product?product_name={long_name}")
    
    def test_write_product_name_exceeds_max_length(self, client):
        """Should reject product names over 100 characters."""
        too_long_name = "A" * 101
        response = client.post("/write", json={
            "product_name": too_long_name,
            "amount": 1
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_whitespace_only_product_name(self, client):
        """Should reject whitespace-only product names."""
        response = client.post("/write", json={
            "product_name": "   ",
            "amount": 10
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_write_missing_product_name(self, client):
        """Should reject requests missing product_name."""
        response = client.post("/write", json={"amount": 10})
        assert response.status_code == 422
    
    def test_write_missing_amount(self, client):
        """Should reject requests missing amount."""
        response = client.post("/write", json={"product_name": "Test"})
        assert response.status_code == 422
    
    def test_write_invalid_json(self, client):
        """Should handle invalid JSON gracefully."""
        response = client.post(
            "/write",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_write_persists_data(self, client):
        """Should persist written data for retrieval."""
        # Write product
        client.post("/write", json={
            "product_name": "TestProduct",
            "amount": 42
        })
        
        # Verify it can be retrieved
        response = client.get("/get_product_amount?product_name=TestProduct")
        assert response.status_code == 200
        assert response.json()["amount"] == 42
