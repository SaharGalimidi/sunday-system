"""
Tests for /delete_product endpoint.
"""
import pytest

class TestDeleteProductEndpoint:
    """Tests for the /delete_product endpoint."""
    
    def test_delete_existing_product(self, client, create_product):
        """Should delete an existing product."""
        create_product("Milk", 10)
        
        response = client.delete("/delete_product?product_name=Milk")
        
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Product deleted"
        assert data["product_name"] == "Milk"
    
    def test_delete_nonexistent_product(self, client):
        """Should return 404 for non-existent product."""
        response = client.delete("/delete_product?product_name=NonExistentProduct")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_delete_rejects_empty_product_name(self, client):
        """Should reject empty product names."""
        response = client.delete("/delete_product?product_name=")
        
        assert response.status_code == 400 or response.status_code == 422
    
    def test_delete_rejects_special_characters(self, client):
        """Should reject product names with special characters."""
        response = client.delete("/delete_product?product_name=Test@Product")
        
        assert response.status_code == 400
    
    def test_product_not_found_after_delete(self, client, create_product):
        """Product should not be found after deletion."""
        create_product("Bread", 3)
        
        # Delete product
        client.delete("/delete_product?product_name=Bread")
        
        # Try to get deleted product
        response = client.get("/get_product_amount?product_name=Bread")
        assert response.status_code == 404
    
    def test_delete_product_with_spaces(self, client, create_product):
        """Should handle deletion of products with spaces in name."""
        create_product("Fresh Milk", 8)
        
        response = client.delete("/delete_product?product_name=Fresh Milk")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Fresh Milk"
    
    def test_delete_product_with_hyphens(self, client, create_product):
        """Should handle deletion of products with hyphens in name."""
        create_product("Low-Fat-Milk", 6)
        
        response = client.delete("/delete_product?product_name=Low-Fat-Milk")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Low-Fat-Milk"
    
    def test_delete_product_with_underscores(self, client, create_product):
        """Should handle deletion of products with underscores in name."""
        create_product("Organic_Eggs", 12)
        
        response = client.delete("/delete_product?product_name=Organic_Eggs")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "Organic_Eggs"
    
    def test_delete_rejects_too_long_product_name(self, client):
        """Should reject product names over 100 characters."""
        long_name = "A" * 101
        response = client.delete(f"/delete_product?product_name={long_name}")
        
        assert response.status_code == 400 or response.status_code == 422
    
    def test_delete_missing_product_name_parameter(self, client):
        """Should return error when product_name parameter is missing."""
        response = client.delete("/delete_product")
        
        assert response.status_code == 422  # Missing required parameter
    
    def test_delete_whitespace_only_product_name(self, client):
        """Should reject whitespace-only product names."""
        response = client.delete("/delete_product?product_name=   ")
        
        assert response.status_code == 400 or response.status_code == 422
    
    def test_delete_idempotent_behavior(self, client, create_product):
        """Deleting same product twice should return 404 on second attempt."""
        create_product("DeleteTest", 5)
        
        # First delete should succeed
        response1 = client.delete("/delete_product?product_name=DeleteTest")
        assert response1.status_code == 200
        
        # Second delete should return 404
        response2 = client.delete("/delete_product?product_name=DeleteTest")
        assert response2.status_code == 404
    
    def test_delete_product_with_zero_amount(self, client, create_product):
        """Should delete product that has zero amount."""
        create_product("EmptyItem", 0)
        
        response = client.delete("/delete_product?product_name=EmptyItem")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "EmptyItem"
    
    def test_delete_product_with_large_amount(self, client, create_product):
        """Should delete product that has large amount."""
        create_product("BulkDelete", 1000000)
        
        response = client.delete("/delete_product?product_name=BulkDelete")
        
        assert response.status_code == 200
        assert response.json()["product_name"] == "BulkDelete"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
