"""Contracts for the water/fertilizer decision module (功能一)."""

from pydantic import BaseModel, Field, model_validator


class EnvironmentDay(BaseModel):
    air_temperature_c: float = Field(..., ge=-10, le=50)
    relative_humidity_pct: float = Field(..., ge=0, le=100)
    solar_radiation_mj_m2_d: float = Field(..., ge=0, le=50)
    wind_speed_m_s: float = Field(0.3, ge=0, le=10)
    net_radiation_mj_m2_d: float | None = Field(None, ge=0, le=50)


class RootZoneState(BaseModel):
    soil_moisture_m3_m3: float = Field(..., ge=0, le=1)
    ec_ds_m: float = Field(..., ge=0, le=20)


class CanopyState(BaseModel):
    lai: float = Field(..., ge=0, le=10)
    kc: float = Field(1.0, ge=0, le=2)


class TargetRange(BaseModel):
    soil_moisture_min: float = Field(..., ge=0, le=1)
    soil_moisture_max: float = Field(..., ge=0, le=1)
    ec_min: float = Field(..., ge=0, le=20)
    ec_max: float = Field(..., ge=0, le=20)

    @model_validator(mode="after")
    def validate_ranges(self) -> "TargetRange":
        if self.soil_moisture_min > self.soil_moisture_max:
            raise ValueError("soil_moisture_min must be <= soil_moisture_max")
        if self.ec_min > self.ec_max:
            raise ValueError("ec_min must be <= ec_max")
        return self


class CostParams(BaseModel):
    water_price_per_mm: float = Field(1.0, ge=0)
    fertilizer_price_per_ec_mm: float = Field(0.2, ge=0)


class DecisionConstraints(BaseModel):
    max_irrigation_mm_per_day: float = Field(8.0, ge=0, le=50)
    max_fertilizer_ec: float = Field(3.0, ge=0, le=10)
    root_depth_m: float = Field(0.3, gt=0.05, le=2.0)
    lai_ref: float = Field(3.0, gt=0.1, le=10.0)


class DecisionRequest(BaseModel):
    zone_id: str
    days: int = Field(3, ge=1, le=14)
    environment: list[EnvironmentDay] = Field(..., min_length=1, max_length=14)
    root_zone: RootZoneState
    canopy: CanopyState
    target: TargetRange
    cost: CostParams = Field(default_factory=CostParams)
    constraints: DecisionConstraints = Field(default_factory=DecisionConstraints)
    selection_weights: tuple[float, float] = (0.6, 0.4)

    @model_validator(mode="after")
    def validate_request(self) -> "DecisionRequest":
        if len(self.environment) != self.days:
            raise ValueError("environment length must equal days")
        if self.selection_weights[0] < 0 or self.selection_weights[1] < 0:
            raise ValueError("selection weights must be non-negative")
        if sum(self.selection_weights) <= 0:
            raise ValueError("at least one selection weight must be positive")
        return self


class DailyPlan(BaseModel):
    day_index: int
    irrigation_mm: float
    fertilizer_ec: float
    et0_mm: float
    etc_mm: float
    predicted_soil_moisture: float
    predicted_ec: float


class ParetoPoint(BaseModel):
    deviation: float
    cost: float
    selected: bool = False


class PlanMetrics(BaseModel):
    deviation: float
    cost: float
    total_irrigation_mm: float
    total_fertilizer_ec: float
    target_violation_days: int
    mean_soil_moisture: float
    mean_ec: float


class DecisionResponse(BaseModel):
    zone_id: str
    horizon_days: int
    selected_plan: list[DailyPlan]
    pareto_front: list[ParetoPoint]
    selected_objectives: dict[str, float]
    metrics: PlanMetrics
    explanation: str
    assumptions: list[str]


class ComparisonResponse(BaseModel):
    zone_id: str
    baseline_name: str
    selection_strategy: str
    optimized: DecisionResponse
    baseline_plan: list[DailyPlan]
    baseline_metrics: PlanMetrics
    optimized_metrics: PlanMetrics
    improvement: dict[str, float | None]
