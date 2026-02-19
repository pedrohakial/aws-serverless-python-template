"""
Health endpoint tests — fast, no DB required.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.unit
async def test_health_returns_200(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.unit
async def test_health_response_body(client: AsyncClient) -> None:
    response = await client.get("/health")
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
