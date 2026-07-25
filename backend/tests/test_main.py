import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    """Verify that the health check endpoint returns 200."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "version": "1.0.0"}


def test_meta_endpoints():
    """Verify metadata configuration endpoints."""
    # Since these require auth, let's verify that request without auth returns 401
    response = client.get("/api/v1/slots/meta/providers")
    assert response.status_code == 401

    response = client.get("/api/v1/slots/meta/rag-types")
    assert response.status_code == 401
