# Greenhouse-CherryTomato

面向单棚多分区温室樱桃番茄的精准管控原型系统。当前阶段先完成后端：FastAPI 服务、统一 JSON 契约、功能一水肥决策最小实现，以及 Neo4j 知识图谱接入。

## 当前进度

- 后端骨架与统一 JSON 契约
- 功能一：基于 FAO-56 Penman-Monteith 与 NSGA-II 的水肥决策最小实现
- 功能一：阈值灌溉基线对比（`/decision/compare`）与合成数据参数标定（`/decision/calibrate`）
- Neo4j 5.25.1 本地安装与接入（单棚 4 分区演示图）
- 功能二（表型观测）与功能三（农事/采收调度）的接口契约和模块骨架，算法待实现
- 后端测试：7 passed

功能二、功能三的完整算法和前端（Vue 3）在后续阶段实现。

参数标定演示：`backend/scripts/calibrate_demo.py`，用已知参数生成带噪声的合成观测，再拟合 Kc 缩放与根深。

## 技术栈

- Python 3.12
- FastAPI + Pydantic + uvicorn
- NumPy + SciPy + pymoo（NSGA-II）
- Neo4j 5.25.1 + Python Driver
- pytest + httpx
- 前端计划：Vue 3 + Vite + ECharts + SVG 分区地图（待实现）

## 目录

```text
Greenhouse-CherryTomato/
├── backend/                 # FastAPI 后端
│   ├── app/
│   │   ├── api/             # HTTP 路由
│   │   ├── contracts/       # Pydantic 请求/响应契约
│   │   ├── modules/         # decision / vision / scheduling
│   │   ├── repositories/    # Neo4j 适配器
│   │   └── main.py
│   ├── scripts/             # 图数据初始化
│   ├── tests/
│   └── requirements.txt
├── frontend/                # 前端占位（后续实现）
├── docs/                    # 架构、接口、选型、问题与进度
├── scripts/                 # 本地启动脚本
└── .env.example
```

## 本地启动

### 1. 启动 Neo4j

无管理员权限时无法安装 Windows 服务，当前使用控制台方式启动：

```powershell
& 'D:\Neo4j\neo4j-community-5.25.1\bin\neo4j.bat' console
```

保持该窗口运行。默认 Bolt：`bolt://127.0.0.1:7687`，浏览器：`http://127.0.0.1:7474`。

### 2. 准备 Python 环境

```powershell
cd D:\Lecture\Project\毕设\Greenhouse-CherryTomato
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. 配置环境变量

在仓库根目录复制 `.env.example` 为 `.env`，填写 Neo4j 密码。当前本地开发密码见 `.env`（未提交到 Git）。

### 4. 初始化演示图

```powershell
cd backend
..\.venv\Scripts\python.exe scripts\seed_graph.py
```

### 5. 启动后端

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

打开 `http://127.0.0.1:8000/docs` 查看 Swagger 文档。

### 6. 运行测试

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
```

## 主要接口

- `GET /api/v1/health`：服务与 Neo4j 连接状态
- `GET /api/v1/zones`：从 Neo4j 读取分区列表
- `POST /api/v1/decision/plan`：功能一水肥决策（当前最小实现）
- `POST /api/v1/decision/compare`：NSGA-II 与阈值灌溉基线对比
- `POST /api/v1/decision/calibrate`：用观测序列标定 Kc 缩放与根深参数

接口细节见 [docs/api.md](docs/api.md)。

## 文档

- [架构说明](docs/architecture.md)
- [接口文档](docs/api.md)
- [技术选型与模型假设](docs/decisions.md)
- [开发中遇到的问题](docs/issues.md)
- [进度与待办](docs/progress.md)
- [本地环境说明](docs/setup.md)

## 范围边界

- 单一大棚内的多个分区，不做多温室、多作物通用平台
- 当前为仿真/原型验证，不是真实大棚生产系统
- 不训练深度学习模型，视觉方案采用传统 CV
- 功能一/功能三当前为仿真内部验证；功能二后续使用公开数据集做外部验证
