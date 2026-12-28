"""Synthetic calibration demo for the water/fertilizer simulator.

The observations are generated from known parameters with Gaussian noise.
This is a method demonstration; replace the observation source with real
greenhouse data when available.
"""

from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import numpy as np

from app.contracts.calibration import (
    CalibrationBounds,
    CalibrationObservation,
    CalibrationParameters,
    CalibrationRequest,
)
from app.contracts.decision import DecisionRequest
from app.modules.decision.calibration import CalibrationService
from app.modules.decision.simulator import ModelParameters, simulate_plan


def build_scenario() -> DecisionRequest:
    return DecisionRequest(
        zone_id="zone-a",
        days=5,
        environment=[
            {
                "air_temperature_c": 24.0,
                "relative_humidity_pct": 65.0,
                "solar_radiation_mj_m2_d": 15.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 25.0,
                "relative_humidity_pct": 62.0,
                "solar_radiation_mj_m2_d": 16.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 26.0,
                "relative_humidity_pct": 58.0,
                "solar_radiation_mj_m2_d": 17.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 25.0,
                "relative_humidity_pct": 60.0,
                "solar_radiation_mj_m2_d": 16.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 24.0,
                "relative_humidity_pct": 64.0,
                "solar_radiation_mj_m2_d": 15.0,
                "wind_speed_m_s": 0.3,
            },
        ],
        root_zone={"soil_moisture_m3_m3": 0.25, "ec_ds_m": 1.8},
        canopy={"lai": 2.5, "kc": 1.1},
        target={
            "soil_moisture_min": 0.26,
            "soil_moisture_max": 0.34,
            "ec_min": 1.6,
            "ec_max": 2.4,
        },
        cost={"water_price_per_mm": 1.0, "fertilizer_price_per_ec_mm": 0.2},
        constraints={
            "max_irrigation_mm_per_day": 8.0,
            "max_fertilizer_ec": 3.0,
            "root_depth_m": 0.3,
            "lai_ref": 3.0,
        },
        selection_weights=[0.6, 0.4],
    )


def main() -> None:
    scenario = build_scenario()
    irrigation = [5.0, 3.0, 4.0, 3.5, 4.5]
    fertilizer = [1.5, 1.2, 1.8, 1.4, 1.6]
    true_parameters = ModelParameters(kc_scale=1.15, root_depth_m=0.34)
    true_simulation = simulate_plan(scenario, irrigation, fertilizer, true_parameters)

    rng = np.random.default_rng(42)
    observations = [
        CalibrationObservation(
            day_index=step.day_index,
            soil_moisture_m3_m3=float(
                step.soil_moisture + rng.normal(0.0, 0.002)
            ),
            ec_ds_m=float(step.ec + rng.normal(0.0, 0.03)),
        )
        for step in true_simulation.steps
    ]

    request = CalibrationRequest(
        scenario=scenario,
        irrigation_mm=irrigation,
        fertilizer_ec=fertilizer,
        observations=observations,
        initial_parameters=CalibrationParameters(kc_scale=1.0, root_depth_m=0.3),
        parameter_bounds=CalibrationBounds(),
    )
    result = CalibrationService().calibrate(request)

    print("true:", true_parameters)
    print("initial:", result.initial_parameters)
    print("calibrated:", result.calibrated_parameters)
    print("rmse_soil_moisture:", result.rmse_soil_moisture)
    print("rmse_ec:", result.rmse_ec)
    print("success:", result.success, result.message)


if __name__ == "__main__":
    main()
