"""Least-squares calibration for the root-zone simulator."""

import numpy as np
from scipy.optimize import least_squares

from app.contracts.calibration import (
    CalibrationParameters,
    CalibrationRequest,
    CalibrationResponse,
)
from app.modules.decision.simulator import ModelParameters, simulate_plan


class CalibrationService:
    def calibrate(self, request: CalibrationRequest) -> CalibrationResponse:
        initial = request.initial_parameters or CalibrationParameters(
            kc_scale=1.0,
            root_depth_m=request.scenario.constraints.root_depth_m,
        )
        bounds = request.parameter_bounds
        lower = np.array([bounds.kc_scale_min, bounds.root_depth_min], dtype=float)
        upper = np.array([bounds.kc_scale_max, bounds.root_depth_max], dtype=float)
        x0 = np.array([initial.kc_scale, initial.root_depth_m], dtype=float)

        if np.any(x0 < lower) or np.any(x0 > upper):
            raise ValueError("initial parameters must lie within parameter bounds")

        def residuals(x: np.ndarray) -> np.ndarray:
            params = ModelParameters(kc_scale=float(x[0]), root_depth_m=float(x[1]))
            simulation = simulate_plan(
                request.scenario,
                request.irrigation_mm,
                request.fertilizer_ec,
                params,
            )
            values: list[float] = []
            for step, observed in zip(simulation.steps, request.observations):
                values.append(
                    (step.soil_moisture - observed.soil_moisture_m3_m3) / 0.01
                )
                values.append((step.ec - observed.ec_ds_m) / 0.1)
            return np.asarray(values, dtype=float)

        result = least_squares(
            residuals,
            x0=x0,
            bounds=(lower, upper),
            method="trf",
            x_scale="jac",
        )
        calibrated = CalibrationParameters(
            kc_scale=float(result.x[0]),
            root_depth_m=float(result.x[1]),
        )
        simulation = simulate_plan(
            request.scenario,
            request.irrigation_mm,
            request.fertilizer_ec,
            ModelParameters(
                kc_scale=calibrated.kc_scale,
                root_depth_m=calibrated.root_depth_m,
            ),
        )
        theta_errors = np.array(
            [
                step.soil_moisture - observed.soil_moisture_m3_m3
                for step, observed in zip(simulation.steps, request.observations)
            ]
        )
        ec_errors = np.array(
            [
                step.ec - observed.ec_ds_m
                for step, observed in zip(simulation.steps, request.observations)
            ]
        )

        return CalibrationResponse(
            calibrated_parameters=calibrated,
            initial_parameters=initial,
            rmse_soil_moisture=float(np.sqrt(np.mean(theta_errors**2))),
            rmse_ec=float(np.sqrt(np.mean(ec_errors**2))),
            success=bool(result.success),
            message=str(result.message),
            n_observations=len(request.observations),
        )
