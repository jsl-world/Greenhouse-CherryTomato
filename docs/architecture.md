# 架构说明

## 系统边界

- 场景：单一大棚、4 个种植分区（演示数据）
- 对象：温室樱桃番茄
- 当前阶段：后端原型；前端与功能二/三完整算法后续实现
- 验证方式：机理仿真 + 公开数据集外部验证；不训练深度学习模型

## 后端分层

```text
frontend (Vue 3, 后续)
        │  HTTP / JSON
        ▼
FastAPI /api/v1
  ├── api/           路由与参数校验
  ├── contracts/     Pydantic 契约（统一 JSON 字段）
  ├── modules/
  │   ├── decision/      功能一：水肥决策
  │   ├── vision/        功能二：表型观测（骨架）
  │   └── scheduling/    功能三：调度（骨架）
  ├── repositories/  Neo4j 适配器
  └── core/          配置
        │
        ▼
     Neo4j
```

依赖方向：`api -> modules -> contracts`，`modules -> repositories`。三个功能模块互不 import 对方内部实现，只通过 JSON 契约衔接。

## 模块边界

### 功能一：水肥决策

- 输入：环境数据、根区水分/EC、LAI、Kc、目标区间、成本与约束
- 输出：每日灌水量、施肥 EC、预测状态、帕累托前沿、选中方案
- 算法：FAO-56 Penman-Monteith → 根区水盐简化模型 → NSGA-II 双目标优化
- 复用仿真器：`simulator.py` 同时服务优化、阈值基线和参数标定
- 基线：`baseline.py` 的阈值灌溉规则；对比接口使用“偏差不劣于基线”的约束筛选
- 标定：`calibration.py` 用最小二乘拟合 `kc_scale` 与 `root_depth_m`
- 目的：验证“机理模型 + 多目标优化”的最小闭环

### 功能二：表型观测（待实现）

- 输入：RGB 图像、相机标定信息
- 输出：LAI、冠幅、果实直径、成熟度及误差
- 算法：相机标定、透视变换、颜色分割、轮廓/几何测量
- 后续用公开成熟度数据集做外部验证

### 功能三：农事与采收调度（待实现）

- 输入：成熟度、产量/水肥计划、工人、时间窗
- 输出：采摘任务、工人分配、冷链时间窗
- 算法：Neo4j 知识图谱规则 + A*/贪心启发式
- 后续在合成场景中与贪心基线对比

## 知识图谱演示数据

`backend/scripts/seed_graph.py` 写入：

- 1 个 `Greenhouse`（单棚多分区）
- 4 个 `Zone`（A–D 区）
- 6 个 `MaturityStage`（绿熟 → 完熟）
- 3 个 `Operation`（灌溉、施肥、采摘）
- 4 个 `Resource`（水、肥料、工人、冷链）
- `Operation-[:REQUIRES]->Resource` 关系

## 当前不做

- 不做多温室、多作物平台
- 不做真实阀门/水泵控制
- 不做真实冷链实验
- 不做前端（本阶段只预留 `frontend/` 目录）
