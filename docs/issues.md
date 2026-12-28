# 开发中遇到的问题

## 2026-12-28 Neo4j 官方下载 403

- 现象：`https://dist.neo4j.org/...` 返回 403；响应正文写明 CloudFront 按国家/地区封禁。
- 排查：不是 Watt Toolkit 的 hosts 代理直接导致；Watt Toolkit 当时把 GitHub 等域名指到 `127.0.0.1`，但 `dist.neo4j.org` 不在 hosts 中。
- 解决：使用用户提供的 CSDN 文章中的小飞机网盘分享页，浏览器渲染出文件后取得下载直链，下载 `neo4j-community-5.25.1-windows.zip`（133.56 MB）。
- 安装位置：`D:\Neo4j\neo4j-community-5.25.1`。
- 环境：Java 21 位于 `D:\jdk`。

## Neo4j 无法以 Windows 服务启动

- 当前用户不是管理员，`neo4j.bat start` 报“Neo4j service is not installed”。
- 临时方案：使用 `neo4j.bat console` 前台启动，保持终端窗口运行。
- 后续如有管理员权限，可执行 `neo4j windows-service install` 安装服务。

## 初始密码设置

- 首次启动前通过 `neo4j-admin dbms set-initial-password` 设置开发密码。
- 密码保存在仓库根目录 `.env`，该文件已被 `.gitignore` 忽略，不提交。

## DSH Windows 沙箱写入权限

- 现象：在项目目录执行命令时出现 `SetNamedSecurityInfoW failed (Win32 5): grantWrite(...)`。
- 影响：普通沙箱命令无法在该目录运行 Python/测试。
- 临时处理：使用完全权限执行项目内命令；Neo4j 数据与代码均在 D 盘。
- 说明：这是运行环境权限问题，不是项目代码问题。

## pytest 警告

- `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.`
- 当前不影响测试；后续如升级 Starlette/FastAPI，再处理。

## 种子脚本导入路径

- 直接运行 `backend/scripts/seed_graph.py` 时曾出现 `ModuleNotFoundError: No module named 'app'`。
- 已在脚本中把 `backend/` 加入 `sys.path`，现在可正常运行。
