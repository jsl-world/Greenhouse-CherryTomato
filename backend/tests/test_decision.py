def _payload():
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


def test_decision_plan(client):
    response = client.post("/api/v1/decision/plan", json=_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["zone_id"] == "zone-a"
    assert body["horizon_days"] == 3
    assert len(body["selected_plan"]) == 3
    assert len(body["pareto_front"]) >= 1
    assert sum(1 for point in body["pareto_front"] if point["selected"]) == 1
    assert "deviation" in body["selected_objectives"]
    assert "cost" in body["selected_objectives"]
    assert "metrics" in body
    assert body["metrics"]["total_irrigation_mm"] >= 0
    assert body["assumptions"]


def test_decision_rejects_environment_length_mismatch(client):
    payload = _payload()
    payload["days"] = 2
    response = client.post("/api/v1/decision/plan", json=payload)
    assert response.status_code == 422


def test_decision_rejects_invalid_target_range(client):
    payload = _payload()
    payload["target"]["soil_moisture_min"] = 0.4
    payload["target"]["soil_moisture_max"] = 0.3
    response = client.post("/api/v1/decision/plan", json=payload)
    assert response.status_code == 422


def test_decision_compare(client):
    response = client.post("/api/v1/decision/compare", json=_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["baseline_name"] == "threshold_irrigation_rule"
    assert body["selection_strategy"] == "baseline_constrained"
    assert len(body["baseline_plan"]) == 3
    assert len(body["optimized"]["selected_plan"]) == 3
    assert body["baseline_metrics"]["target_violation_days"] >= 0
    assert body["optimized_metrics"]["target_violation_days"] >= 0
    assert (
        body["optimized_metrics"]["deviation"]
        <= body["baseline_metrics"]["deviation"] + 1e-9
    )
    assert body["optimized_metrics"]["cost"] <= body["baseline_metrics"]["cost"] + 1e-9
    assert "deviation_reduction_pct" in body["improvement"]
    assert "cost_reduction_pct" in body["improvement"]
