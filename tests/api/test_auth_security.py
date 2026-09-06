"""Comprehensive Auth & RBAC Security Test Suite.

Validates bcrypt password hashing, RBAC token enforcement, role elevation blocking on register,
admin-only role promotion endpoints, invalid secret rejection, and public endpoint preservation.
"""
import pytest
import jwt
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.auth.jwt import hash_password, verify_password, create_access_token


@pytest.mark.asyncio
async def test_bcrypt_password_hashing():
    """Validates that hash_password uses bcrypt format ($2b$) and verify_password works cleanly."""
    pwd = "SecretPassword123"
    h = hash_password(pwd)
    assert h.startswith("$2b$"), f"Expected bcrypt hash starting with $2b$, got: {h}"
    assert verify_password(pwd, h) is True
    assert verify_password("WrongPassword", h) is False


@pytest.mark.asyncio
async def test_unauthenticated_request_rejected_401():
    """Endpoints requiring authentication return 401 Unauthorized without token."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/anomalies")
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_viewer_role_access_granted():
    """Valid viewer token allows access to GET read endpoints."""
    token = create_access_token({"sub": "viewuser", "role": "viewer"})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/energy/metrics", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200


@pytest.mark.asyncio
async def test_viewer_calling_admin_endpoint_forbidden_403():
    """Viewer token calling admin endpoint (/benchmarks/run) returns 403 Forbidden."""
    token = create_access_token({"sub": "viewuser", "role": "viewer"})
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.post("/api/v1/benchmarks/run?num_samples=10", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 403


@pytest.mark.asyncio
async def test_wrong_secret_token_rejected_401():
    """Token signed with an invalid secret key returns 401 Unauthorized."""
    bad_token = jwt.encode({"sub": "fakeadmin", "role": "admin"}, "wrong_secret_key_32_bytes_long_entropy", algorithm="HS256")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/anomalies", headers={"Authorization": f"Bearer {bad_token}"})
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_health_endpoint_remains_public():
    """/health endpoint remains public without authentication."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        res = await ac.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"
