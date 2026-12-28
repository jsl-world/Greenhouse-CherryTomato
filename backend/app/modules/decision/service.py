"""Water/fertilizer decision service using NSGA-II and a threshold baseline."""

from typing import Any

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import Problem
from pymoo.optimize import minimize

from app.contracts.decision import (
    ComparisonResponse,
    DecisionRequest,
    DecisionResponse,
    DailyPlan,
    ParetoPoint,
    PlanMetrics,
)
from app.modules.decision.baseline import ThresholdBaselineService
from app.modules.decision.simulator import (
    ModelParameters,
    SimulationResult,
    simulate_plan,
)

ASSUMPTIONS = [
    "Penman-Monteith uses 0.77 * solar radiation as a simple net-radiation approximation when net radiation is not provided.",
    "Soil water is a single root-zone bucket; excess water is clipped at 0.55 m3/m3 and deficit at 0.05 m3/m3.",
    "EC is a single root-zone concentration state mixed by irrigation and concentrated by ET.",
    "NSGA-II is run on a small horizon (default 3 days) as a feasibility prototype, not a calibrated production model.",
    "The baseline is a threshold rule: irrigate to target max when soil moisture is below target min; fertilize when EC is below target min.",
]


class WaterFertilizerProblem(Problem):
    def __init__(self, request: DecisionRequest) -> None:
        self.request = request
        self.params = ModelParameters(root_depth_m=request.constraints.root_depth_m)
        n_var = request.days * 2
        xl = np.array([0.0] * request.days + [0.0] * request.days, dtype=float)
        xu = np.array(
            [request.constraints.max_irrigation_mm_per_day] * request.days
            + [request.constraints.max_fertilizer_ec] * request.days,
            dtype=float,
        )
        super().__init__(n_var=n_var, n_obj=2, n_ieq_constr=0, xl=xl, xu=xu)

    def _evaluate(self, X: np.ndarray, out: dict[str, Any], *args: Any, **kwargs: Any) -> None:
        objectives = np.zeros((len(X), 2), dtype=float)
        for index, x in enumerate(X):
            result = simulate_plan(
                self.request,
                x[: self.request.days],
                x[self.request.days :],
                self.params,
            )
            objectives[index] = [result.deviation, result.cost]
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


def _select_weighted(front: np.ndarray, weights: tuple[float, float]) -> int:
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


def _metrics(result: SimulationResult) -> PlanMetrics:
    return PlanMetrics(
        deviation=result.deviation,
        cost=result.cost,
        total_irrigation_mm=result.total_irrigation_mm,
        total_fertilizer_ec=result.total_fertilizer_ec,
        target_violation_days=result.target_violation_days,
        mean_soil_moisture=result.mean_soil_moisture,
        mean_ec=result.mean_ec,
    )


def _daily_plans(result: SimulationResult) -> list[DailyPlan]:
    return [
        DailyPlan(
            day_index=step.day_index,
            irrigation_mm=step.irrigation_mm,
            fertilizer_ec=step.fertilizer_ec,
            et0_mm=step.et0_mm,
            etc_mm=step.etc_mm,
            predicted_soil_moisture=step.soil_moisture,
            predicted_ec=step.ec,
        )
        for step in result.steps
    ]


def _reduction_pct(baseline: float, optimized: float) -> float | None:
    if abs(baseline) < 1e-12:
        return None
    return (baseline - optimized) / baseline * 100.0


class DecisionService:
    def _solve(
        self, request: DecisionRequest
    ) -> tuple[WaterFertilizerProblem, np.ndarray, np.ndarray]:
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
        return problem, objectives[front], variables[front]

    def _build_response(
        self,
        request: DecisionRequest,
        problem: WaterFertilizerProblem,
        front_objectives: np.ndarray,
        front_variables: np.ndarray,
        selected_index: int,
        strategy_text: str,
    ) -> DecisionResponse:
        selected_variables = front_variables[selected_index]
        simulation = simulate_plan(
            request,
            selected_variables[: request.days],
            selected_variables[request.days :],
            problem.params,
        )
        pareto_points = [
            ParetoPoint(
                deviation=float(point[0]),
                cost=float(point[1]),
                selected=(index == selected_index),
            )
            for index, point in enumerate(front_objectives)
        ]
        return DecisionResponse(
            zone_id=request.zone_id,
            horizon_days=request.days,
            selected_plan=_daily_plans(simulation),
            pareto_front=pareto_points,
            selected_objectives={
                "deviation": simulation.deviation,
                "cost": simulation.cost,
            },
            metrics=_metrics(simulation),
            explanation=f"NSGA-II minimizes target-range deviation and water/fertilizer cost. {strategy_text}",
            assumptions=ASSUMPTIONS,
        )

    def plan(self, request: DecisionRequest) -> DecisionResponse:
        problem, front_objectives, front_variables = self._solve(request)
        selected_index = _select_weighted(front_objectives, request.selection_weights)
        return self._build_response(
            request=request,
            problem=problem,
            front_objectives=front_objectives,
            front_variables=front_variables,
            selected_index=selected_index,
            strategy_text=(
                "The selected point is the normalized weighted-sum solution "
                f"with weights {request.selection_weights}."
            ),
        )

    def compare(self, request: DecisionRequest) -> ComparisonResponse:
        problem, front_objectives, front_variables = self._solve(request)
        baseline = ThresholdBaselineService().plan(request)
        baseline_metrics = _metrics(baseline)

        candidates = [
            index
            for index, point in enumerate(front_objectives)
            if point[0] <= baseline_metrics.deviation + 1e-12
        ]
        if candidates:
            selected_index = min(
                candidates,
                key=lambda index: (front_objectives[index][1], front_objectives[index][0]),
            )
            selection_strategy = "baseline_constrained"
            strategy_text = (
                "For the comparison, the selected point is the minimum-cost Pareto "
                "point whose deviation is no worse than the threshold baseline "
                "(constraint screening)."
            )
        else:
            selected_index = _select_weighted(front_objectives, request.selection_weights)
            selection_strategy = "weighted_fallback"
            strategy_text = (
                "No Pareto point met the baseline deviation; the normalized weighted "
                f"selection with weights {request.selection_weights} was used as fallback."
            )

        optimized = self._build_response(
            request=request,
            problem=problem,
            front_objectives=front_objectives,
            front_variables=front_variables,
            selected_index=selected_index,
            strategy_text=strategy_text,
        )
        optimized_metrics = optimized.metrics
        improvement = {
            "deviation_reduction_pct": _reduction_pct(
                baseline_metrics.deviation, optimized_metrics.deviation
            ),
            "cost_reduction_pct": _reduction_pct(
                baseline_metrics.cost, optimized_metrics.cost
            ),
            "irrigation_reduction_pct": _reduction_pct(
                baseline_metrics.total_irrigation_mm,
                optimized_metrics.total_irrigation_mm,
            ),
        }
        return ComparisonResponse(
            zone_id=request.zone_id,
            baseline_name=ThresholdBaselineService.baseline_name,
            selection_strategy=selection_strategy,
            optimized=optimized,
            baseline_plan=_daily_plans(baseline),
            baseline_metrics=baseline_metrics,
            optimized_metrics=optimized_metrics,
            improvement=improvement,
        )
