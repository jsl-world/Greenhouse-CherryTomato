"""Threshold-based irrigation/fertigation baseline for comparison."""

from app.contracts.decision import DecisionRequest
from app.modules.decision.simulator import (
    ModelParameters,
    SimulationResult,
    simulate_step,
)


class ThresholdBaselineService:
    baseline_name = "threshold_irrigation_rule"

    def plan(self, request: DecisionRequest) -> SimulationResult:
        params = ModelParameters(root_depth_m=request.constraints.root_depth_m)
        theta = request.root_zone.soil_moisture_m3_m3
        ec = request.root_zone.ec_ds_m
        steps = []

        for day in range(request.days):
            irrigation = 0.0
            if theta < request.target.soil_moisture_min:
                needed = (
                    (request.target.soil_moisture_max - theta)
                    * 1000.0
                    * params.root_depth_m
                )
                irrigation = min(
                    request.constraints.max_irrigation_mm_per_day,
                    max(0.0, needed),
                )

            fertilizer = 0.0
            if ec < request.target.ec_min:
                fertilizer = min(
                    request.constraints.max_fertilizer_ec,
                    request.target.ec_max,
                )

            step = simulate_step(
                request=request,
                day_index=day,
                soil_moisture=theta,
                ec=ec,
                irrigation_mm=irrigation,
                fertilizer_ec=fertilizer,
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
