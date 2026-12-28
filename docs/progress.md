# 进度与待办

## 已完成

- 仓库克隆到 `D:\Lecture\Project\毕设\Greenhouse-CherryTomato`
- 安装 Neo4j 5.25.1 到 `D:\Neo4j`，Java 21 使用 `D:\jdk`
- 创建 Python 3.12 虚拟环境 `.venv`，安装后端依赖
- 后端骨架：FastAPI、配置、Neo4j 适配器、健康检查、分区查询
- 统一契约：`common`、`decision`、`observation`、`scheduling`
- 功能一最小实现：FAO-56 ET0 + 根区水盐简化模型 + NSGA-II
- 演示图：1 个温室、4 个分区、6 个成熟度阶段、3 个操作、4 个资源
- 后端测试：5 passed

## 待办

- 功能二：OpenCV 传统 CV 流水线、相机标定、成熟度/果径测量
- 功能二：公开数据集 AerialYield-T2M 的评测脚本与指标
- 功能三：图谱规则、A*/贪心调度、时间窗
- 前端：Vue 3 + 2D 分区地图 + 任务面板
- 功能一：本地参数标定、基线对比、消融实验
- 文档：补充实验记录与论文素材
- Git：按功能小步提交，不自动 push

## 验证边界

当前只完成仿真/原型阶段验证；真实大棚数据、真实冷链实验不在当前范围。
