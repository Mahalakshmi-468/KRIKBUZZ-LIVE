"""Pydantic schemas for health endpoints."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Exact competition contract for GET /api/health."""

    status: Literal["ok"]
