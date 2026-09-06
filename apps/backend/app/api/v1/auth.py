"""Authentication API Endpoints.

Provides /register, /login, /me, and admin-only /users/{user_id}/role endpoints.
"""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import (
    create_access_token,
    get_current_user,
    get_db_session,
    hash_password,
    require_role,
    verify_password,
)
from app.models.user import User

router = APIRouter()


class UserRegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLoginRequest(BaseModel):
    username: str
    password: str


class RoleUpdateRequest(BaseModel):
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


@router.post("/register", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def register(
    req: UserRegisterRequest, db: AsyncSession = Depends(get_db_session)
) -> Dict[str, Any]:
    """Registers a new user account (always defaults to viewer role for security)."""
    stmt = select(User).where((User.username == req.username) | (User.email == req.email))
    res = await db.execute(stmt)
    existing = res.scalars().first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered",
        )

    user = User(
        username=req.username,
        email=req.email,
        hashed_password=hash_password(req.password),
        role="viewer",  # Security: Self-registration ALWAYS creates a viewer
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return {
        "message": "User registered successfully",
        "id": user.id,
        "username": user.username,
        "role": user.role,
    }


@router.post("/login", response_model=TokenResponse)
async def login(
    req: UserLoginRequest, db: AsyncSession = Depends(get_db_session)
) -> TokenResponse:
    """Authenticates user credentials and returns JWT access token."""
    stmt = select(User).where(User.username == req.username)
    res = await db.execute(stmt)
    user = res.scalars().first()

    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Re-hash legacy HMAC passwords to bcrypt on successful login
    if not user.hashed_password.startswith("$2"):
        user.hashed_password = hash_password(req.password)
        await db.commit()

    token = create_access_token(data={"sub": user.username, "role": user.role})
    return TokenResponse(access_token=token, role=user.role)


@router.get("/me", response_model=Dict[str, Any])
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Returns currently authenticated user profile."""
    return current_user


@router.patch("/users/{user_id}/role", response_model=Dict[str, Any])
async def update_user_role(
    user_id: int,
    req: RoleUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    admin_user: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Admin-only endpoint for modifying user permissions and role promotion."""
    if req.role not in ("admin", "operator", "viewer"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role. Allowed values: admin, operator, viewer",
        )

    stmt = select(User).where(User.id == user_id)
    res = await db.execute(stmt)
    user = res.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} not found",
        )

    user.role = req.role
    await db.commit()
    await db.refresh(user)

    return {
        "message": "User role updated successfully",
        "id": user.id,
        "username": user.username,
        "role": user.role,
    }
