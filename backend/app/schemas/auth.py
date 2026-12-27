"""Pydantic schemas for authentication endpoints."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SignupRequest(BaseModel):
    """Exact contract for POST /api/auth/signup."""

    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    name: str = Field(min_length=1, max_length=120)


class LoginRequest(BaseModel):
    """Exact contract for POST /api/auth/login."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserPublic(BaseModel):
    """Public user object returned in auth responses."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: Literal["fan", "admin"]


class UserProfile(UserPublic):
    """Extended profile response for GET /api/auth/me."""

    created_at: datetime


class AuthResponse(BaseModel):
    """Exact contract returned by signup and login."""

    token: str
    user: UserPublic
