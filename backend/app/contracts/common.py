"""Shared API contracts."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    neo4j_connected: bool


class ZoneSummary(BaseModel):
    id: str
    name: str
    area_m2: float | None = None
    crop: str | None = None
    stage: str | None = None
