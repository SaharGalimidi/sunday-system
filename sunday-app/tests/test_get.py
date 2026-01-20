"""
Tests for /get_product_amount endpoint.
"""
import pytest


class TestGetProductAmountEndpoint:
    """Tests for the /get_product_amount endpoint."""
    
    def test_get_existing_product(self, client, create_product):
        """Should return product amount for existing product."""
        create_product("Apples", 25)
        
        response = client.get("/get_product_amount?product_name=Apples")
        
        assert response.status_code == 200
        data = response.json()
        assert data["product_name"] == "Apples"
        assert data["amount"] == 25
    
    def test_get_nonexistent_product(self, client):
        """Should return 404 for non-existent product."""
        response = client.get("/get_product_amount?product_name=NonExistentProduct")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_get_rejects_empty_product_name(self, client):
        """Should reject empty product names."""
        response = client.get("/get_product_amount?product_name=")
        
        assert response.status_code == 400 or response.status_code == 422
    
    def test_get_rejects_special_characters(self, client):
        """Should reject product names with special characters."""
        response = client.get("/get_product_amount?product_name=Test@Product")
        
        assert response.status_code == 400
    
    def test_get_product_with_spaces(self, client, create_product):
        """Should handle product names with spaces."""
        create_product("Fresh Milk", 10)
        
        response = client.get("/get_product_amount?product_name=Fresh Milk")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Fresh Milk"
        assert response.json()["amount"] == 10
    
    def test_get_product_with_hyphens(self, client, create_product):
        """Should handle product names with hyphens."""
        create_product("Low-Fat-Milk", 5)
        
        response = client.get("/get_product_amount?product_name=Low-Fat-Milk")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Low-Fat-Milk"
    
    def test_get_product_with_underscores(self, client, create_product):
        """Should handle product names with underscores."""
        create_product("Organic_Apples", 15)
        
        response = client.get("/get_product_amount?product_name=Organic_Apples")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Organic_Apples"
        
        # Cleanup
        client.delete("/delete_product?product_name=Organic_Apples")
    
    def test_get_product_case_sensitivity(self, client, create_product):
        """Test case sensitivity of product lookup."""
        create_product("Apples", 20)
        
        # This tests the actual behavior - it may be case-sensitive or not
        response_lowercase = client.get("/get_product_amount?product_name=apples")
        response_uppercase = client.get("/get_product_amount?product_name=APPLES")
        response_exact = client.get("/get_product_amount?product_name=Apples")
        
        # Exact match should work
        assert response_exact.status_code == 200
        # Case variations depend on implementation
        # Just verify they return valid responses (200 or 404)
        assert response_lowercase.status_code in [200, 404]
        assert response_uppercase.status_code in [200, 404]
    
    def test_get_product_with_zero_amount(self, client, create_product):
        """Should return product with zero amount."""
        create_product("EmptyStock", 0)
        
        response = client.get("/get_product_amount?product_name=EmptyStock")
        
        assert response.status_code == 200
        assert response.json()["amount"] == 0
        
        # Cleanup
        client.delete("/delete_product?product_name=EmptyStock")
    
    def test_get_product_with_large_amount(self, client, create_product):
        """Should return product with large amount."""
        create_product("BulkItem", 1000000)
        
        response = client.get("/get_product_amount?product_name=BulkItem")
        
        assert response.status_code == 200
        assert response.json()["amount"] == 1000000
        
        # Cleanup
        client.delete("/delete_product?product_name=BulkItem")
    
    def test_get_rejects_too_long_product_name(self, client):
        """Should reject product names over 100 characters."""
        long_name = "A" * 101
        response = client.get(f"/get_product_amount?product_name={long_name}")
        
        assert response.status_code == 400 or response.status_code == 422
    
    def test_get_missing_product_name_parameter(self, client):
        """Should return error when product_name parameter is missing."""
        response = client.get("/get_product_amount")
        
        assert response.status_code == 422  # Missing required parameter
    
    def test_get_whitespace_only_product_name(self, client):
        """Should reject whitespace-only product names."""
        response = client.get("/get_product_amount?product_name=   ")
        
        assert response.status_code == 400 or response.status_code == 422


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
