"""Health check schemas."""

from typing import Any, Dict, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    timestamp: str


class DependencyStatus(BaseModel):
    name: str
    status: str  # healthy | degraded | unavailable
    details: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


class DependenciesHealthResponse(BaseModel):
    overall_status: str
    dependencies: Dict[str, DependencyStatus]
