"""Contracts for parameter calibration of the water/fertilizer simulator."""

from pydantic import BaseModel, Field, model_validator

from app.contracts.decision import DecisionRequest


class CalibrationObservation(BaseModel):
    day_index: int = Field(..., ge=1)
    soil_moisture_m3_m3: float = Field(..., ge=0, le=1)
    ec_ds_m: float = Field(..., ge=0, le=20)


class CalibrationParameters(BaseModel):
    kc_scale: float = Field(1.0, gt=0, le=3.0)
    root_depth_m: float = Field(0.3, gt=0.05, le=2.0)


class CalibrationBounds(BaseModel):
    kc_scale_min: float = Field(0.5, gt=0, le=3.0)
    kc_scale_max: float = Field(2.0, gt=0, le=3.0)
    root_depth_min: float = Field(0.1, gt=0.05, le=2.0)
    root_depth_max: float = Field(1.0, gt=0.05, le=2.0)

    @model_validator(mode="after")
    def validate_bounds(self) -> "CalibrationBounds":
        if self.kc_scale_min >= self.kc_scale_max:
            raise ValueError("kc_scale_min must be < kc_scale_max")
        if self.root_depth_min >= self.root_depth_max:
            raise ValueError("root_depth_min must be < root_depth_max")
        return self


class CalibrationRequest(BaseModel):
    scenario: DecisionRequest
    irrigation_mm: list[float] = Field(..., min_length=1, max_length=14)
    fertilizer_ec: list[float] = Field(..., min_length=1, max_length=14)
    observations: list[CalibrationObservation] = Field(..., min_length=1, max_length=14)
    initial_parameters: CalibrationParameters | None = None
    parameter_bounds: CalibrationBounds = Field(default_factory=CalibrationBounds)

    @model_validator(mode="after")
    def validate_lengths(self) -> "CalibrationRequest":
        count = self.scenario.days
        if len(self.irrigation_mm) != count:
            raise ValueError("irrigation_mm length must equal scenario.days")
        if len(self.fertilizer_ec) != count:
            raise ValueError("fertilizer_ec length must equal scenario.days")
        if len(self.observations) != count:
            raise ValueError("observations length must equal scenario.days")
        return self


class CalibrationResponse(BaseModel):
    calibrated_parameters: CalibrationParameters
    initial_parameters: CalibrationParameters
    rmse_soil_moisture: float
    rmse_ec: float
    success: bool
    message: str
    n_observations: int
