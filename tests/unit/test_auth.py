"""
Authentication unit tests.
"""
import pytest
from httpx import AsyncClient

from app.core.security import create_access_token, decode_access_token, get_password_hash, verify_password


@pytest.mark.unit
def test_password_hash_and_verify() -> None:
    password = "super-secret-password"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)


@pytest.mark.unit
def test_create_and_decode_token() -> None:
    user_id = "test-user-uuid-1234"
    token = create_access_token(subject=user_id)
    assert token

    token_data = decode_access_token(token)
    assert token_data.sub == user_id


@pytest.mark.unit
def test_decode_invalid_token() -> None:
    with pytest.raises(ValueError, match="Invalid token"):
        decode_access_token("not.a.valid.jwt")


@pytest.mark.unit
async def test_login_with_wrong_credentials(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "nonexistent@example.com", "password": "wrong"},
    )
    assert response.status_code == 401


@pytest.mark.unit
async def test_create_user_and_login(client: AsyncClient) -> None:
    # Register
    reg_response = await client.post(
        "/api/v1/users/",
        json={
            "email": "test@example.com",
            "full_name": "Test User",
            "password": "strongpassword123",
        },
    )
    assert reg_response.status_code == 201
    user_data = reg_response.json()
    assert user_data["email"] == "test@example.com"

    # Login
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "test@example.com", "password": "strongpassword123"},
    )
    assert login_response.status_code == 200
    token_data = login_response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
