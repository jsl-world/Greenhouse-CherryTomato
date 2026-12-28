"""Reusable root-zone water/EC simulator for optimization, baseline and calibration."""

from dataclasses import dataclass
from typing import Sequence

from app.contracts.decision import DecisionRequest
from app.modules.decision.et0 import fao56_et0


@dataclass(frozen=True)
class ModelParameters:
    kc_scale: float = 1.0
    root_depth_m: float = 0.3


@dataclass
class StepResult:
    day_index: int
    irrigation_mm: float
    fertilizer_ec: float
    et0_mm: float
    etc_mm: float
    soil_moisture: float
    ec: float
    deviation_contribution: float
    cost_contribution: float
    within_target: bool


@dataclass
class SimulationResult:
    steps: list[StepResult]
    deviation: float
    cost: float
    total_irrigation_mm: float
    total_fertilizer_ec: float
    target_violation_days: int
    mean_soil_moisture: float
    mean_ec: float


def simulate_step(
    request: DecisionRequest,
    day_index: int,
    soil_moisture: float,
    ec: float,
    irrigation_mm: float,
    fertilizer_ec: float,
    params: ModelParameters,
) -> StepResult:
    env = request.environment[day_index]
    kc_eff = (
        request.canopy.kc
        * min(1.0, request.canopy.lai / request.constraints.lai_ref)
        * params.kc_scale
    )
    et0 = fao56_et0(
        air_temperature_c=env.air_temperature_c,
        relative_humidity_pct=env.relative_humidity_pct,
        solar_radiation_mj_m2_d=env.solar_radiation_mj_m2_d,
        wind_speed_m_s=env.wind_speed_m_s,
        net_radiation_mj_m2_d=env.net_radiation_mj_m2_d,
    )
    etc = max(0.0, kc_eff * et0)

    water_mm = max(1.0, soil_moisture * 1000.0 * params.root_depth_m)
    after_irrigation = water_mm + irrigation_mm
    ec_mixed = (
        (ec * water_mm + fertilizer_ec * irrigation_mm) / after_irrigation
        if after_irrigation > 0
        else ec
    )
    after_et = after_irrigation - etc
    ec = ec_mixed * after_irrigation / after_et if after_et > 1.0 else ec_mixed

    theta = soil_moisture + (irrigation_mm - etc) / 1000.0 / params.root_depth_m
    theta = min(max(theta, 0.05), 0.55)
    ec = min(max(ec, 0.05), 20.0)

    deviation = 0.0
    if theta < request.target.soil_moisture_min:
        deviation += (
            (request.target.soil_moisture_min - theta)
            / max(0.01, request.target.soil_moisture_min)
        ) ** 2
    elif theta > request.target.soil_moisture_max:
        deviation += (
            (theta - request.target.soil_moisture_max)
            / max(0.01, request.target.soil_moisture_max)
        ) ** 2
    if ec < request.target.ec_min:
        deviation += ((request.target.ec_min - ec) / max(0.1, request.target.ec_min)) ** 2
    elif ec > request.target.ec_max:
        deviation += ((ec - request.target.ec_max) / max(0.1, request.target.ec_max)) ** 2

    cost = (
        request.cost.water_price_per_mm * irrigation_mm
        + request.cost.fertilizer_price_per_ec_mm * fertilizer_ec * irrigation_mm
    )
    within_target = (
        request.target.soil_moisture_min <= theta <= request.target.soil_moisture_max
        and request.target.ec_min <= ec <= request.target.ec_max
    )
    return StepResult(
        day_index=day_index + 1,
        irrigation_mm=float(irrigation_mm),
        fertilizer_ec=float(fertilizer_ec),
        et0_mm=float(et0),
        etc_mm=float(etc),
        soil_moisture=float(theta),
        ec=float(ec),
        deviation_contribution=float(deviation),
        cost_contribution=float(cost),
        within_target=within_target,
    )


def simulate_plan(
    request: DecisionRequest,
    irrigation_mm: Sequence[float],
    fertilizer_ec: Sequence[float],
    params: ModelParameters | None = None,
) -> SimulationResult:
    if len(irrigation_mm) != request.days or len(fertilizer_ec) != request.days:
        raise ValueError("irrigation_mm and fertilizer_ec must match days")
    if params is None:
        params = ModelParameters(root_depth_m=request.constraints.root_depth_m)

    theta = request.root_zone.soil_moisture_m3_m3
    ec = request.root_zone.ec_ds_m
    steps: list[StepResult] = []
    for day in range(request.days):
        step = simulate_step(
            request=request,
            day_index=day,
            soil_moisture=theta,
            ec=ec,
            irrigation_mm=float(irrigation_mm[day]),
            fertilizer_ec=float(fertilizer_ec[day]),
            params=params,
        )
        steps.append(step)
        theta = step.soil_moisture
        ec = step.ec

    return SimulationResult(
        steps=steps,
        deviation=float(sum(step.deviation_contribution for step in steps)),
        cost=float(sum(step.cost_contribution for step in steps)),
        total_irrigation_mm=float(sum(step.irrigation_mm for step in steps)),
        total_fertilizer_ec=float(sum(step.fertilizer_ec for step in steps)),
        target_violation_days=sum(1 for step in steps if not step.within_target),
        mean_soil_moisture=float(sum(step.soil_moisture for step in steps) / len(steps)),
        mean_ec=float(sum(step.ec for step in steps) / len(steps)),
    )
