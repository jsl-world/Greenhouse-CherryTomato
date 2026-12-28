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

## 预留契约

`contracts/observation.py` 与 `contracts/scheduling.py` 已定义功能二/三的数据结构，但对应路由尚未开放，待后续实现。
