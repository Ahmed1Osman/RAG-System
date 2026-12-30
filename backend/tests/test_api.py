"""
API endpoint tests.

Tests for all API endpoints in the RAG Portfolio backend.
"""

import pytest
from fastapi.testclient import TestClient


class TestHealthEndpoints:
    """Tests for health check endpoints."""
    
    def test_root_endpoint(self, client: TestClient):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "docs" in data
    
    def test_health_check(self, client: TestClient):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
    
    def test_readiness_check(self, client: TestClient):
        """Test readiness check endpoint."""
        response = client.get("/health/ready")
        assert response.status_code == 200
        
        data = response.json()
        assert "ready" in data
        assert "services" in data


class TestChatEndpoints:
    """Tests for chat API endpoints."""
    
    def test_create_session(self, client: TestClient):
        """Test creating a new chat session."""
        response = client.post(
            "/api/v1/chat/sessions",
            json={"title": "Test Session"},
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data
        assert data["title"] == "Test Session"
        assert data["is_active"] is True
    
    def test_list_sessions(self, client: TestClient):
        """Test listing chat sessions."""
        # Create a session first
        client.post("/api/v1/chat/sessions", json={"title": "Test"})
        
        response = client.get("/api/v1/chat/sessions")
        assert response.status_code == 200
        
        data = response.json()
        assert "sessions" in data
        assert "total_count" in data
    
    def test_get_nonexistent_session(self, client: TestClient):
        """Test getting a non-existent session returns 404."""
        response = client.get(
            "/api/v1/chat/sessions/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404


class TestDocumentEndpoints:
    """Tests for document API endpoints."""
    
    def test_list_documents(self, client: TestClient):
        """Test listing documents."""
        response = client.get("/api/v1/documents")
        assert response.status_code == 200
        
        data = response.json()
        assert "documents" in data
        assert "total_count" in data
        assert "processed_count" in data
    
    def test_get_nonexistent_document(self, client: TestClient):
        """Test getting a non-existent document returns 404."""
        response = client.get(
            "/api/v1/documents/00000000-0000-0000-0000-000000000000"
        )
        assert response.status_code == 404
    
    def test_upload_non_pdf_file(self, client: TestClient):
        """Test uploading a non-PDF file is rejected."""
        response = client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.txt", b"test content", "text/plain")},
        )
        assert response.status_code == 400
        assert "PDF" in response.json()["detail"]


class TestMetricsEndpoints:
    """Tests for metrics API endpoints."""
    
    def test_get_system_metrics(self, client: TestClient):
        """Test getting system metrics."""
        response = client.get("/api/v1/metrics/system")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_documents" in data
        assert "total_chunks" in data
        assert "total_chat_sessions" in data
    
    def test_get_evaluation_summary(self, client: TestClient):
        """Test getting evaluation summary."""
        response = client.get("/api/v1/metrics/evaluations/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_evaluations" in data
    
    def test_unavailable_evaluation_is_not_stored(self, client: TestClient, monkeypatch):
        """An evaluation without scores is reported but not saved."""
        from app.services.evaluation_service import get_evaluation_service
        
        monkeypatch.setattr(get_evaluation_service(), "_ragas_available", False)
        before = client.get("/api/v1/metrics/evaluations").json()
        
        response = client.post(
            "/api/v1/metrics/evaluate",
            json={"query": "Q", "response": "A", "contexts": ["C"]},
        )
        
        assert response.status_code == 200
        assert response.json()["status"] == "unavailable"
        assert client.get("/api/v1/metrics/evaluations").json() == before
    
    def test_list_evaluations(self, client: TestClient):
        """Test listing evaluations."""
        response = client.get("/api/v1/metrics/evaluations")
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list)


class TestPipelineEndpoints:
    """Tests for pipeline API endpoints."""
    
    def test_get_pipeline_status(self, client: TestClient):
        """Test getting pipeline status."""
        response = client.get("/api/v1/pipeline/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "ingestion" in data
        assert "embedding" in data
        assert "evaluation" in data
    
    def test_list_pipeline_runs(self, client: TestClient):
        """Test listing pipeline runs."""
        response = client.get("/api/v1/pipeline/runs")
        assert response.status_code == 200
        
        data = response.json()
        assert "runs" in data
        assert "total_count" in data


class TestAPIRoot:
    """Tests for API root endpoint."""
    
    def test_api_v1_root(self, client: TestClient):
        """Test API v1 root endpoint."""
        response = client.get("/api/v1/")
        assert response.status_code == 200
        
        data = response.json()
        assert "version" in data
        assert data["version"] == "v1"
        assert "endpoints" in data
