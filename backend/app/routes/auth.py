"""Authentication endpoints: register, login, refresh, upgrade guest."""
from __future__ import annotations

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException

from app.auth import (
    authenticate,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user_id,
    register_credentials,
)
from app.db import get_conn
from contextlib import closing

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class RegisterPayload(BaseModel):
    user_id: int
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    parental_consent: bool = False


class LoginPayload(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class RefreshPayload(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: int


class StatusMsg(BaseModel):
    status: str


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterPayload) -> TokenResponse:
    """Register credentials for an existing (guest) user. Age-aware consent gate."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (payload.user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user["age"] < 18 and not payload.parental_consent:
        raise HTTPException(status_code=400, detail="Parental consent required for users under 18")

    register_credentials(payload.user_id, payload.email, payload.password)

    return TokenResponse(
        access_token=create_access_token(payload.user_id),
        refresh_token=create_refresh_token(payload.user_id),
        user_id=payload.user_id,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginPayload) -> TokenResponse:
    user_id = authenticate(payload.email, payload.password)
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
        user_id=user_id,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshPayload) -> TokenResponse:
    data = decode_token(payload.refresh_token)
    if data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type")
    user_id = int(data["sub"])
    return TokenResponse(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
        user_id=user_id,
    )


@router.get("/me")
def me(user_id: int = Depends(get_current_user_id)):
    """Return the current authenticated user's profile."""
    with closing(get_conn()) as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"user_id": user["id"], "nickname": user["nickname"], "track_id": user["track_id"]}
