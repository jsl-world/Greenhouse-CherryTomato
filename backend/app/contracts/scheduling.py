"""Contracts for the agriculture/harvest scheduling module (功能三)."""

from datetime import datetime

from pydantic import BaseModel, Field


class HarvestTask(BaseModel):
    id: str
    zone_id: str
    priority: int = Field(1, ge=1, le=5)
    time_window_start: datetime | None = None
    time_window_end: datetime | None = None
    status: str = "pending"


class ScheduleRequest(BaseModel):
    tasks: list[HarvestTask] = Field(default_factory=list)
    workers: list[str] = Field(default_factory=list)
    cold_chain_window_minutes: int = Field(120, ge=0)


class ScheduleResponse(BaseModel):
    assignments: dict[str, list[str]] = Field(default_factory=dict)
    makespan_minutes: float | None = None
    time_window_satisfaction_rate: float | None = None
    total_distance_m: float | None = None
