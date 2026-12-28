"""Minimal water/fertilizer decision service using NSGA-II."""

from typing import Any

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import Problem
from pymoo.optimize import minimize

from app.contracts.decision import (
    DecisionRequest,
    DecisionResponse,
    DailyPlan,
    ParetoPoint,
)
from app.modules.decision.et0 import fao56_et0

ASSUMPTIONS = [
    "Penman-Monteith uses 0.77 * solar radiation as a simple net-radiation approximation when net radiation is not provided.",
    "Soil water is a single root-zone bucket; excess water is clipped at 0.55 m3/m3 and deficit at 0.05 m3/m3.",
    "EC is a single root-zone concentration state mixed by irrigation and concentrated by ET.",
    "NSGA-II is run on a small horizon (default 3 days) as a feasibility prototype, not a calibrated production model.",
]


class WaterFertilizerProblem(Problem):
    def __init__(self, request: DecisionRequest) -> None:
        self.request = request
        n_var = request.days * 2
        xl = np.array([0.0] * request.days + [0.0] * request.days, dtype=float)
        xu = np.array(
            [request.constraints.max_irrigation_mm_per_day] * request.days
            + [request.constraints.max_fertilizer_ec] * request.days,
            dtype=float,
        )
        super().__init__(n_var=n_var, n_obj=2, n_ieq_constr=0, xl=xl, xu=xu)

    def simulate(self, x: np.ndarray) -> tuple[float, float, list[dict[str, Any]]]:
        req = self.request
        theta = req.root_zone.soil_moisture_m3_m3
        ec = req.root_zone.ec_ds_m
        kc_eff = req.canopy.kc * min(1.0, req.canopy.lai / req.constraints.lai_ref)
        deviation = 0.0
        cost = 0.0
        plans: list[dict[str, Any]] = []

        for day in range(req.days):
            env = req.environment[day]
            irrigation = float(x[day])
            fertilizer_ec = float(x[req.days + day])

            et0 = fao56_et0(
                air_temperature_c=env.air_temperature_c,
                relative_humidity_pct=env.relative_humidity_pct,
                solar_radiation_mj_m2_d=env.solar_radiation_mj_m2_d,
                wind_speed_m_s=env.wind_speed_m_s,
                net_radiation_mj_m2_d=env.net_radiation_mj_m2_d,
            )
            etc = max(0.0, kc_eff * et0)

            water_mm = max(1.0, theta * 1000.0 * req.constraints.root_depth_m)
            after_irrigation = water_mm + irrigation
            ec_mixed = (
                (ec * water_mm + fertilizer_ec * irrigation) / after_irrigation
                if after_irrigation > 0
                else ec
            )
            after_et = after_irrigation - etc
            ec = ec_mixed * after_irrigation / after_et if after_et > 1.0 else ec_mixed

            theta = theta + (irrigation - etc) / 1000.0 / req.constraints.root_depth_m
            theta = min(max(theta, 0.05), 0.55)
            ec = min(max(ec, 0.05), 20.0)

            if theta < req.target.soil_moisture_min:
                deviation += (
                    (req.target.soil_moisture_min - theta)
                    / max(0.01, req.target.soil_moisture_min)
                ) ** 2
            elif theta > req.target.soil_moisture_max:
                deviation += (
                    (theta - req.target.soil_moisture_max)
                    / max(0.01, req.target.soil_moisture_max)
                ) ** 2
            if ec < req.target.ec_min:
                deviation += (
                    (req.target.ec_min - ec) / max(0.1, req.target.ec_min)
                ) ** 2
            elif ec > req.target.ec_max:
                deviation += (
                    (ec - req.target.ec_max) / max(0.1, req.target.ec_max)
                ) ** 2

            cost += (
                req.cost.water_price_per_mm * irrigation
                + req.cost.fertilizer_price_per_ec_mm * fertilizer_ec * irrigation
            )
            plans.append(
                {
                    "day_index": day + 1,
                    "irrigation_mm": irrigation,
                    "fertilizer_ec": fertilizer_ec,
                    "et0_mm": et0,
                    "etc_mm": etc,
                    "predicted_soil_moisture": theta,
                    "predicted_ec": ec,
                }
            )

        return deviation, cost, plans

    def _evaluate(self, X: np.ndarray, out: dict[str, Any], *args: Any, **kwargs: Any) -> None:
        objectives = np.zeros((len(X), 2), dtype=float)
        for index, x in enumerate(X):
            deviation, cost, _ = self.simulate(x)
            objectives[index] = [deviation, cost]
        out["F"] = objectives


def _pareto_mask(objectives: np.ndarray) -> np.ndarray:
    n = len(objectives)
    mask = np.ones(n, dtype=bool)
    for i in range(n):
        if not mask[i]:
            continue
        for j in range(n):
            if i == j or not mask[i]:
                continue
            if np.all(objectives[j] <= objectives[i]) and np.any(
                objectives[j] < objectives[i]
            ):
                mask[i] = False
    return mask


def _select_plan(
    front: np.ndarray, weights: tuple[float, float]
) -> int:
    minimum = front.min(axis=0)
    maximum = front.max(axis=0)
    span = maximum - minimum
    normalized = np.zeros_like(front)
    for column in range(front.shape[1]):
        if span[column] > 1e-12:
            normalized[:, column] = (front[:, column] - minimum[column]) / span[column]
    weight_sum = weights[0] + weights[1]
    w0, w1 = weights[0] / weight_sum, weights[1] / weight_sum
    score = w0 * normalized[:, 0] + w1 * normalized[:, 1]
    return int(np.argmin(score))


class DecisionService:
    def plan(self, request: DecisionRequest) -> DecisionResponse:
        problem = WaterFertilizerProblem(request)
        algorithm = NSGA2(pop_size=24, eliminate_duplicates=True)
        result = minimize(problem, algorithm, ("n_gen", 25), seed=42, verbose=False)

        if result.F is None or result.X is None or len(result.F) == 0:
            raise RuntimeError("NSGA-II did not produce a feasible population")

        objectives = np.asarray(result.F, dtype=float)
        variables = np.asarray(result.X, dtype=float)
        finite = np.isfinite(objectives).all(axis=1)
        objectives = objectives[finite]
        variables = variables[finite]
        if len(objectives) == 0:
            raise RuntimeError("NSGA-II produced no finite solutions")

        front = _pareto_mask(objectives)
        front_objectives = objectives[front]
        front_variables = variables[front]
        selected_index = _select_plan(front_objectives, request.selection_weights)
        selected_deviation, selected_cost, selected_plan = problem.simulate(
            front_variables[selected_index]
        )

        pareto_points = [
            ParetoPoint(
                deviation=float(point[0]),
                cost=float(point[1]),
                selected=(index == selected_index),
            )
            for index, point in enumerate(front_objectives)
        ]
        selected_plan_models = [DailyPlan(**plan) for plan in selected_plan]

        return DecisionResponse(
            zone_id=request.zone_id,
            horizon_days=request.days,
            selected_plan=selected_plan_models,
            pareto_front=pareto_points,
            selected_objectives={
                "deviation": float(selected_deviation),
                "cost": float(selected_cost),
            },
            explanation=(
                "NSGA-II minimizes target-range deviation and water/fertilizer "
                "cost; the selected point is the normalized weighted-sum solution "
                f"with weights {request.selection_weights}."
            ),
            assumptions=ASSUMPTIONS,
        )
