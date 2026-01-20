"""
Integration tests for complete workflows and input validation edge cases.
"""
import pytest

class TestIntegration:
    """Integration tests for complete workflows."""
    
    def test_create_read_update_delete_workflow(self, client):
        """Test complete CRUD workflow."""
        product_name = "IntegrationTest"
        
        # Create
        response = client.post("/write", json={
            "product_name": product_name,
            "amount": 100
        })
        assert response.status_code == 200
        
        # Read
        response = client.get(f"/get_product_amount?product_name={product_name}")
        assert response.status_code == 200
        assert response.json()["amount"] == 100
        
        # Update
        response = client.post("/write", json={
            "product_name": product_name,
            "amount": 200
        })
        assert response.status_code == 200
        
        # Verify update
        response = client.get(f"/get_product_amount?product_name={product_name}")
        assert response.json()["amount"] == 200
        
        # Delete
        response = client.delete(f"/delete_product?product_name={product_name}")
        assert response.status_code == 200
        
        # Verify deletion
        response = client.get(f"/get_product_amount?product_name={product_name}")
        assert response.status_code == 404
    
    def test_multiple_products(self, client):
        """Test managing multiple products simultaneously."""
        products = [
            {"product_name": "Apples", "amount": 10},
            {"product_name": "Bananas", "amount": 20},
            {"product_name": "Oranges", "amount": 30}
        ]
        
        # Create all products
        for product in products:
            response = client.post("/write", json=product)
            assert response.status_code == 200
        
        # Verify all products
        for product in products:
            response = client.get(f"/get_product_amount?product_name={product['product_name']}")
            assert response.status_code == 200
            assert response.json()["amount"] == product["amount"]
        
        # Clean up
        for product in products:
            client.delete(f"/delete_product?product_name={product['product_name']}")
    
    def test_update_preserves_other_products(self, client):
        """Updating one product should not affect others."""
        # Create two products
        client.post("/write", json={"product_name": "Apples", "amount": 10})
        client.post("/write", json={"product_name": "Bananas", "amount": 20})
        
        # Update only Apples
        client.post("/write", json={"product_name": "Apples", "amount": 50})
        
        # Verify Bananas unchanged
        response = client.get("/get_product_amount?product_name=Bananas")
        assert response.status_code == 200
        assert response.json()["amount"] == 20
        
        # Verify Apples updated
        response = client.get("/get_product_amount?product_name=Apples")
        assert response.status_code == 200
        assert response.json()["amount"] == 50
    
    def test_delete_preserves_other_products(self, client):
        """Deleting one product should not affect others."""
        # Create two products
        client.post("/write", json={"product_name": "Milk", "amount": 5})
        client.post("/write", json={"product_name": "Bread", "amount": 3})
        
        # Delete only Milk
        client.delete("/delete_product?product_name=Milk")
        
        # Verify Bread still exists
        response = client.get("/get_product_amount?product_name=Bread")
        assert response.status_code == 200
        assert response.json()["amount"] == 3
    
    def test_recreate_after_delete(self, client):
        """Should be able to recreate a product after deleting it."""
        product_name = "RecreateTest"
        
        # Create product
        client.post("/write", json={"product_name": product_name, "amount": 100})
        
        # Delete product
        client.delete(f"/delete_product?product_name={product_name}")
        
        # Recreate with different amount
        response = client.post("/write", json={"product_name": product_name, "amount": 50})
        assert response.status_code == 200
        
        # Verify new amount
        response = client.get(f"/get_product_amount?product_name={product_name}")
        assert response.status_code == 200
        assert response.json()["amount"] == 50
        
        # Cleanup
        client.delete(f"/delete_product?product_name={product_name}")
    
    def test_health_reflects_app_state(self, client):
        """Health endpoint should reflect operational state."""
        # Perform some operations and check health
        client.post("/write", json={"product_name": "HealthTest", "amount": 1})
        
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["database"] == "connected"
        
        # Cleanup
        client.delete("/delete_product?product_name=HealthTest")


class TestInputValidation:
    """Tests for input validation edge cases."""
    
    def test_product_name_max_length(self, client):
        """Should accept product names up to 100 characters."""
        long_name = "A" * 100
        response = client.post("/write", json={
            "product_name": long_name,
            "amount": 1
        })
        
        assert response.status_code == 200
        
        # Cleanup
        client.delete(f"/delete_product?product_name={long_name}")
    
    def test_product_name_exceeds_max_length(self, client):
        """Should reject product names over 100 characters."""
        too_long_name = "A" * 101
        response = client.post("/write", json={
            "product_name": too_long_name,
            "amount": 1
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_whitespace_only_product_name(self, client):
        """Should reject whitespace-only product names."""
        response = client.post("/write", json={
            "product_name": "   ",
            "amount": 10
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_missing_required_fields(self, client):
        """Should reject requests with missing required fields."""
        # Missing amount
        response = client.post("/write", json={"product_name": "Test"})
        assert response.status_code == 422
        
        # Missing product_name
        response = client.post("/write", json={"amount": 10})
        assert response.status_code == 422
    
    def test_invalid_json(self, client):
        """Should handle invalid JSON gracefully."""
        response = client.post(
            "/write",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_null_values(self, client):
        """Should reject null values for required fields."""
        response = client.post("/write", json={
            "product_name": None,
            "amount": 10
        })
        assert response.status_code == 422
        
        response = client.post("/write", json={
            "product_name": "Test",
            "amount": None
        })
        assert response.status_code == 422
    
    def test_wrong_type_amount(self, client):
        """Should reject non-integer amounts."""
        # String amount
        response = client.post("/write", json={
            "product_name": "Test",
            "amount": "ten"
        })
        assert response.status_code == 422
        
        # Float amount (may be accepted and truncated, or rejected)
        response = client.post("/write", json={
            "product_name": "Test",
            "amount": 10.5
        })
        # FastAPI typically truncates floats to int, but let's verify behavior
        assert response.status_code in [200, 422]
    
    def test_extra_fields_ignored(self, client):
        """Extra fields in request should be ignored."""
        response = client.post("/write", json={
            "product_name": "ExtraFieldTest",
            "amount": 5,
            "extra_field": "should be ignored",
            "another_extra": 123
        })
        
        assert response.status_code == 200
        
        # Cleanup
        client.delete("/delete_product?product_name=ExtraFieldTest")
    
    def test_numeric_string_product_name(self, client):
        """Product name can be a numeric string."""
        response = client.post("/write", json={
            "product_name": "12345",
            "amount": 10
        })
        
        assert response.status_code == 200
        
        # Verify retrieval
        response = client.get("/get_product_amount?product_name=12345")
        assert response.status_code == 200
        
        # Cleanup
        client.delete("/delete_product?product_name=12345")
    
    def test_unicode_product_name_rejected(self, client):
        """Non-alphanumeric unicode characters should be rejected."""
        response = client.post("/write", json={
            "product_name": "Äpfel",
            "amount": 10
        })
        
        # Should be rejected due to special characters
        assert response.status_code == 422


class TestConcurrentOperations:
    """Tests simulating concurrent-like operations."""
    
    def test_rapid_updates(self, client):
        """Rapid successive updates should all succeed."""
        product_name = "RapidUpdate"
        
        # Create initial product
        client.post("/write", json={"product_name": product_name, "amount": 0})
        
        # Rapid updates
        for i in range(1, 11):
            response = client.post("/write", json={
                "product_name": product_name,
                "amount": i * 10
            })
            assert response.status_code == 200
        
        # Verify final value
        response = client.get(f"/get_product_amount?product_name={product_name}")
        assert response.status_code == 200
        assert response.json()["amount"] == 100
        
        # Cleanup
        client.delete(f"/delete_product?product_name={product_name}")
    
    def test_interleaved_operations(self, client):
        """Interleaved operations on different products."""
        products = ["ProductA", "ProductB", "ProductC"]
        
        # Interleaved creates and reads
        for i, product in enumerate(products):
            client.post("/write", json={"product_name": product, "amount": (i + 1) * 10})
            
            # Read a previous product if exists
            if i > 0:
                prev_product = products[i - 1]
                response = client.get(f"/get_product_amount?product_name={prev_product}")
                assert response.status_code == 200
        
        # Cleanup
        for product in products:
            client.delete(f"/delete_product?product_name={product}")

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
