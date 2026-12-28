from app.contracts.decision import DecisionRequest
from app.modules.decision.simulator import ModelParameters, simulate_plan


def _scenario_payload():
    return {
        "zone_id": "zone-a",
        "days": 3,
        "environment": [
            {
                "air_temperature_c": 24.0,
                "relative_humidity_pct": 65.0,
                "solar_radiation_mj_m2_d": 15.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 25.0,
                "relative_humidity_pct": 60.0,
                "solar_radiation_mj_m2_d": 16.0,
                "wind_speed_m_s": 0.3,
            },
            {
                "air_temperature_c": 26.0,
                "relative_humidity_pct": 58.0,
                "solar_radiation_mj_m2_d": 17.0,
                "wind_speed_m_s": 0.3,
            },
        ],
        "root_zone": {"soil_moisture_m3_m3": 0.25, "ec_ds_m": 1.8},
        "canopy": {"lai": 2.5, "kc": 1.1},
        "target": {
            "soil_moisture_min": 0.26,
            "soil_moisture_max": 0.34,
            "ec_min": 1.6,
            "ec_max": 2.4,
        },
        "cost": {
            "water_price_per_mm": 1.0,
            "fertilizer_price_per_ec_mm": 0.2,
        },
        "constraints": {
            "max_irrigation_mm_per_day": 8.0,
            "max_fertilizer_ec": 3.0,
            "root_depth_m": 0.3,
            "lai_ref": 3.0,
        },
        "selection_weights": [0.6, 0.4],
    }


def test_calibration_recovers_synthetic_parameters(client):
    scenario_payload = _scenario_payload()
    scenario = DecisionRequest(**scenario_payload)
    irrigation = [4.0, 3.0, 4.5]
    fertilizer = [1.5, 1.8, 1.6]
    true_parameters = ModelParameters(kc_scale=1.15, root_depth_m=0.34)
    simulation = simulate_plan(scenario, irrigation, fertilizer, true_parameters)

    calibration_payload = {
        "scenario": scenario_payload,
        "irrigation_mm": irrigation,
        "fertilizer_ec": fertilizer,
        "observations": [
            {
                "day_index": step.day_index,
                "soil_moisture_m3_m3": step.soil_moisture,
                "ec_ds_m": step.ec,
            }
            for step in simulation.steps
        ],
        "initial_parameters": {"kc_scale": 1.0, "root_depth_m": 0.3},
        "parameter_bounds": {
            "kc_scale_min": 0.5,
            "kc_scale_max": 2.0,
            "root_depth_min": 0.1,
            "root_depth_max": 1.0,
        },
    }

    response = client.post("/api/v1/decision/calibrate", json=calibration_payload)
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert abs(body["calibrated_parameters"]["kc_scale"] - 1.15) < 0.02
    assert abs(body["calibrated_parameters"]["root_depth_m"] - 0.34) < 0.01
    assert body["rmse_soil_moisture"] < 1e-6
    assert body["rmse_ec"] < 1e-6
