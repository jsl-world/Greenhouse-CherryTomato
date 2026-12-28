# 接口文档

Base URL：`http://127.0.0.1:8000/api/v1`

## 健康检查

`GET /health`

```json
{
  "status": "ok",
  "service": "Greenhouse CherryTomato API",
  "version": "0.1.0",
  "neo4j_connected": true
}
```

Neo4j 不可用时仍返回 200，但 `neo4j_connected` 为 `false`。

## 分区列表

`GET /zones`

```json
[
  {"id": "zone-a", "name": "A区", "area_m2": 32.0, "crop": "cherry_tomato", "stage": "fruiting"}
]
```

数据来自 Neo4j。Neo4j 不可用时返回 503。

## 功能一：水肥决策

`POST /decision/plan`

请求示例：

```json
{
  "zone_id": "zone-a",
  "days": 3,
  "environment": [
    {
      "air_temperature_c": 24.0,
      "relative_humidity_pct": 65.0,
      "solar_radiation_mj_m2_d": 15.0,
      "wind_speed_m_s": 0.3
    },
    {
      "air_temperature_c": 25.0,
      "relative_humidity_pct": 60.0,
      "solar_radiation_mj_m2_d": 16.0,
      "wind_speed_m_s": 0.3
    },
    {
      "air_temperature_c": 26.0,
      "relative_humidity_pct": 58.0,
      "solar_radiation_mj_m2_d": 17.0,
      "wind_speed_m_s": 0.3
    }
  ],
  "root_zone": {"soil_moisture_m3_m3": 0.25, "ec_ds_m": 1.8},
  "canopy": {"lai": 2.5, "kc": 1.1},
  "target": {
    "soil_moisture_min": 0.26,
    "soil_moisture_max": 0.34,
    "ec_min": 1.6,
    "ec_max": 2.4
  },
  "cost": {
    "water_price_per_mm": 1.0,
    "fertilizer_price_per_ec_mm": 0.2
  },
  "constraints": {
    "max_irrigation_mm_per_day": 8.0,
    "max_fertilizer_ec": 3.0,
    "root_depth_m": 0.3,
    "lai_ref": 3.0
  },
  "selection_weights": [0.6, 0.4]
}
```

响应包含：

- `selected_plan`：每日灌水量、施肥 EC、ET0/ETc、预测土壤水分/EC
- `pareto_front`：目标值列表及 `selected` 标记
- `selected_objectives`：选中方案的 deviation/cost
- `explanation` 与 `assumptions`：选择策略与模型假设

`environment` 长度必须等于 `days`；目标区间最小值必须不大于最大值，否则返回 422。

## 功能一：基线对比

`POST /decision/compare`

请求体与 `/decision/plan` 相同。响应包含：

- `baseline_name`：`threshold_irrigation_rule`
- `selection_strategy`：`baseline_constrained` 或 `weighted_fallback`
- `optimized`：对比场景下选中的优化方案
- `baseline_plan` / `baseline_metrics`
- `optimized_metrics`
- `improvement`：相对基线的偏差、成本、灌水量下降百分比（`null` 表示基线为 0）

阈值的基线规则：土壤水分低于目标下限时补到目标上限；EC 低于目标下限时施肥。对比时从帕累托前沿中选择“状态偏差不高于基线”的最小成本解；若没有满足条件的解，则回退到归一化加权选择。

## 功能一：参数标定

`POST /decision/calibrate`

请求包含：

- `scenario`：与 `/decision/plan` 相同的场景
- `irrigation_mm`：标定数据中的每日灌水量
- `fertilizer_ec`：每日施肥 EC
- `observations`：每日土壤水分/EC 观测
- `initial_parameters`：初始 `kc_scale`、`root_depth_m`
- `parameter_bounds`：参数上下界

响应包含标定后的 `kc_scale`、`root_depth_m`、土壤水分 RMSE、EC RMSE 和优化器状态。

当前使用合成数据演示，脚本见 `backend/scripts/calibrate_demo.py`。

## 预留契约

`contracts/observation.py` 与 `contracts/scheduling.py` 已定义功能二/三的数据结构，但对应路由尚未开放，待后续实现。
