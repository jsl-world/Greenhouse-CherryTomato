"""Contracts for the phenotype observation module (功能二)."""

from datetime import datetime

from pydantic import BaseModel, Field


class PhenotypeObservation(BaseModel):
    zone_id: str
    observed_at: datetime | None = None
    lai: float | None = Field(None, ge=0, le=10)
    canopy_width_cm: float | None = Field(None, ge=0)
    fruit_diameter_mm: float | None = Field(None, ge=0)
    maturity_stage: str | None = None
    confidence: float | None = Field(None, ge=0, le=1)
    source: str = "rgb_cv"
