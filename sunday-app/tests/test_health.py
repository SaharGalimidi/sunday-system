"""
Tests for the /health endpoint.
"""
import pytest


class TestHealthEndpoint:
    """Tests for the health check endpoint."""
    
    def test_health_check_returns_200(self, client):
        """Health endpoint should return 200 status."""
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_health_check_returns_correct_structure(self, client):
        """Health endpoint should return correct JSON structure."""
        response = client.get("/health")
        data = response.json()
        
        assert "status" in data
        assert "database" in data
        assert "version" in data
    
    def test_health_check_database_connected(self, client):
        """Health endpoint should report database as connected."""
        response = client.get("/health")
        data = response.json()
        
        assert data["database"] == "connected"
        assert data["status"] == "healthy"
    
    def test_health_check_version_format(self, client):
        """Health endpoint should return valid version format."""
        response = client.get("/health")
        data = response.json()
        
        # Version should be a non-empty string
        assert isinstance(data["version"], str)
        assert len(data["version"]) > 0
        # Version should follow semver-like format (x.y.z)
        parts = data["version"].split(".")
        assert len(parts) >= 2
