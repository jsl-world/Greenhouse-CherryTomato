# 本地环境说明

## 路径

- 代码仓库：`D:\Lecture\Project\毕设\Greenhouse-CherryTomato`
- Python 虚拟环境：仓库根目录 `.venv`
- Neo4j：`D:\Neo4j\neo4j-community-5.25.1`
- Java：`D:\jdk`（Java 21）
- 数据与日志：Neo4j 安装目录下的 `data`、`logs`

## 启动顺序

1. 启动 Neo4j 控制台（保持窗口运行）：

```powershell
& 'D:\Neo4j\neo4j-community-5.25.1\bin\neo4j.bat' console
```

2. 启动后端：

```powershell
cd D:\Lecture\Project\毕设\Greenhouse-CherryTomato\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

3. 打开 `http://127.0.0.1:8000/docs`。

## 环境变量

仓库根目录 `.env`（不提交）：

```dotenv
NEO4J_URI=bolt://127.0.0.1:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password
```

## 常用命令

```powershell
# 初始化演示图
cd D:\Lecture\Project\毕设\Greenhouse-CherryTomato\backend
..\.venv\Scripts\python.exe scripts\seed_graph.py

# 运行测试
..\.venv\Scripts\python.exe -m pytest -q

# 参数标定演示（合成数据 + 噪声）
..\.venv\Scripts\python.exe scripts\calibrate_demo.py

# 查看 Neo4j 服务状态（需要已安装 Windows 服务；当前未安装）
# & 'D:\Neo4j\neo4j-community-5.25.1\bin\neo4j.bat' status
```

## 备注

- 当前没有管理员权限，Neo4j 不能装成 Windows 服务，采用 `console` 方式启动。
- 不要把 `.env` 提交到 Git；`NEO4J_PASSWORD` 只保留在本地。
