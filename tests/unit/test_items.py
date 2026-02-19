"""
Item CRUD unit tests.
"""
import pytest
from httpx import AsyncClient


async def _create_user_and_get_token(client: AsyncClient, email: str = "user@example.com") -> str:
    await client.post(
        "/api/v1/users/",
        json={"email": email, "full_name": "Test User", "password": "testpass123"},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "testpass123"},
    )
    return resp.json()["access_token"]


@pytest.mark.unit
async def test_create_item(client: AsyncClient) -> None:
    token = await _create_user_and_get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        "/api/v1/items/",
        json={"title": "My First Item", "description": "Test description"},
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "My First Item"
    assert "id" in data


@pytest.mark.unit
async def test_list_items_empty(client: AsyncClient) -> None:
    token = await _create_user_and_get_token(client, "list@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/items/", headers=headers)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.unit
async def test_get_item_not_found(client: AsyncClient) -> None:
    token = await _create_user_and_get_token(client, "notfound@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/items/nonexistent-uuid", headers=headers)
    assert response.status_code == 404


@pytest.mark.unit
async def test_delete_item(client: AsyncClient) -> None:
    token = await _create_user_and_get_token(client, "delete@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create
    create_resp = await client.post(
        "/api/v1/items/",
        json={"title": "To Delete"},
        headers=headers,
    )
    item_id = create_resp.json()["id"]

    # Delete
    del_resp = await client.delete(f"/api/v1/items/{item_id}", headers=headers)
    assert del_resp.status_code == 204

    # Confirm gone
    get_resp = await client.get(f"/api/v1/items/{item_id}", headers=headers)
    assert get_resp.status_code == 404


@pytest.mark.unit
async def test_unauthorized_access(client: AsyncClient) -> None:
    response = await client.get("/api/v1/items/")
    assert response.status_code == 401
