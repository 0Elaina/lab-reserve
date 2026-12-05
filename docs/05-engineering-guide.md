# 工程与协作指南

## 1. 仓库区域职责边界

本项目为单仓（Monorepo），按逻辑职责划分为以下区域（具体源码结构以代码仓库为准，文档不维护文件树）：

| 区域 | 职责说明 |
| --- | --- |
| `backend` | FastAPI 后端工程（`src/` 包布局），由 `uv` 独立管理 Python 3.12 依赖、Alembic 迁移与服务启动。 |
| `frontend` | 前端多端容器，使用 `pnpm workspace` 管理 Web 与共享 TS 包，并为未来客户端预留平级位置。 |
| `frontend/web` | 面向普通用户的 React Web 应用。 |
| `frontend/admin` | 面向管理员的 React Web 后台应用。 |
| `frontend/packages` | 前端内部共享包区域，沉淀被多个前端端复用的请求封装、共享类型、通用工具或基础组件。 |
| `frontend/desktop`（预留） | 未来 Electron 桌面端位置，可直接接入同一 `pnpm workspace` 复用共享包。 |
| `frontend/mobile`（预留） | 未来 Flutter 移动端位置，独立使用 Dart/Flutter 工具链，通过 `/api/v1` 对接后端。 |
| `docs` | 长期稳定的项目架构、需求、数据库设计、接口设计与工程规范文档。 |

## 2. 本地开发端口规划

| 服务 / 应用 | 默认端口 | 说明 |
| --- | --- | --- |
| 后端 API（FastAPI / Uvicorn） | `8000` | 提供 `/api/v1` 接口及开发环境 OpenAPI 文档（`/docs`）。 |
| 用户端 Web（`frontend/web`） | `5173` | Vite 开发服务器，通过环境变量或代理对接后端 `8000`。 |
| 管理端 Web（`frontend/admin`） | `5174` | 固定独立端口，避免与用户端并行启动时端口冲突。 |

## 3. 环境变量与配置来源

- **忽略规则分层**：仓库根目录、后端与前端各自维护所属范围的 `.gitignore`（根目录仅忽略操作系统、IDE 与全局日志产物；后端忽略 `.venv`、Python 缓存、`.ruff_cache`、本地 `.env` 与 SQLite 数据库文件；前端忽略 `node_modules`、构建产物与本地环境变量文件）。
- **后端**：在 `backend` 下通过 `.env.example` 声明全部配置项模板与非敏感默认值，本地运行配置写在 `.env`（由 `pydantic-settings` 加载）。真实 `.env` 与本地 SQLite 数据库文件（`*.db`、`*.sqlite*`、`-wal`/`-shm`）列入 `backend/.gitignore`，禁止提交到仓库。
- **前端**：各 Web 应用（`frontend/web`、`frontend/admin`）分别维护 `.env.example` 与本地 `.env.local`，遵循 Vite 约定仅将需暴露给浏览器的配置以 `VITE_` 前缀命名（例如后端 API 基地址）。

## 4. SQLite 引擎运行基线

- 后端在 SQLAlchemy 异步引擎建立连接时，统一通过连接事件启用以下 SQLite 参数：
  - `PRAGMA foreign_keys=ON`：强制执行外键完整性约束。
  - `PRAGMA journal_mode=WAL`：开启预写日志以支持并发读并改善读写阻塞。
  - `PRAGMA busy_timeout=5000`：设置 5 秒锁等待阈值，减少并发写入偶发锁异常。
- 所有数据库结构变更均通过 Alembic 迁移脚本管理，不绕过迁移直接手工改动表结构。

## 5. 常用工程命令约定

各端完成脚手架初始化后，常规本地开发与质量检查命令均遵循对应工具链标准：

- **后端（在 `backend` 目录执行）**：
  - 安装/同步依赖：`uv sync`
  - 启动开发服务：`uv run uvicorn lab_reserve.main:app --reload --port 8000`
  - 代码检查与格式化：`uv run ruff check .`、`uv run ruff format .`
  - 数据库迁移：`uv run alembic upgrade head`
- **前端（在 `frontend` 目录通过 `pnpm workspace` 执行）**：
  - 安装依赖：`pnpm install`
  - 按应用启动开发服务：`pnpm --filter <app-name> dev`
  - 代码检查与格式化：在对应包或工作区运行 `eslint` 与 `prettier` 脚本。

## 6. API 通用协议约定

- **路由版本前缀**：所有业务接口统一挂载在 `/api/v1` 下。
- **成功响应信封**：返回标准 HTTP 状态码（如 `200` / `201`），响应体统一为：
  ```json
  {
    "code": "SUCCESS",
    "message": "响应成功",
    "data": {}
  }
  ```
- **错误响应约定**：返回语义对应的 HTTP `4xx` / `5xx` 状态码，响应体统一保持 `code` / `message` / `data` 三字段（`code` 为全大写下划线错误码，`data` 恒为 `null`）；具体错误码随实现同步归档至 `docs/04-api-design/00-error-codes.md`。

## 7. Git 协作规则

### 7.1 分支模型（GitHub Flow）

- **唯一长期主分支**：`main`，始终保持可构建、可运行状态，不在 `main` 上直接堆积未验收的功能代码。
- **短生命周期工作分支**：所有开发、修复、重构与文档更新均从最新 `main` 切出独立分支，命名格式为 `<prefix>/<short-topic>`（全小写、连字符分隔）：
  - `feat/<topic>`：新功能或模块开发（如 `feat/backend-scaffold`、`feat/lab-management`）
  - `fix/<topic>`：缺陷修复
  - `docs/<topic>`：纯文档新增或修订
  - `refactor/<topic>`：不改变外部行为的结构重构
  - `chore/<topic>`：工程配置、依赖升级、脚手架与工具链维护

### 7.2 提交信息规范（Conventional Commits）

采用单行格式，摘要使用简洁明确的中文：

```text
<type>(<scope>): <中文简短摘要>
```

- **允许的 `type`**：
  - `feat`：新增功能或业务能力
  - `fix`：修复缺陷
  - `docs`：文档变更
  - `refactor`：代码重构（非新功能、非修 Bug）
  - `style`：仅格式化/缩进/空白等不影响逻辑的调整
  - `chore`：工程脚手架、依赖、配置与构建调整
  - `perf`：性能优化
  - `test`：测试新增或修改
- **`scope` 约定**：优先标识受影响的仓库区域，模块明确时可进一步细化：
  - 区域级：`backend`、`web`、`admin`、`shared`、`docs`、`repo`
  - 模块级示例：`backend/auth`、`backend/labs`、`web/booking`、`admin/dashboard`
- **提交示例**：
  - `docs(repo): 初始化项目上下文与工程协作文档`
  - `chore(backend): 初始化 FastAPI 与 uv 工程骨架`
  - `feat(backend/labs): 实现实验室分类与基础信息查询接口`

### 7.3 小步提交与合并策略

- **单一内聚提交**：每次提交聚焦单一独立意图，常规代码提交控制在约 50~200 行净变更；未提交改动跨职责或接近 250~300 行时先拆分提交再继续开发。
- **精准暂存**：提交前使用 `git status` / `git diff` 核对改动，按路径显式 `git add`，避免盲目全量暂存带入无关或敏感文件。
- **合并回主分支**：分支验收完成后切回 `main`，使用 **`git merge --no-ff <branch>`** 合并，在主干保留清晰的小步原子提交与功能分支边界；合并完成并确认无误后删除本地与远程已合入分支（`git branch -d <branch>`）。
- **本地门禁方式**：不配置本地 Git Hooks；每次提交前依托 IDE 检查并按需手动运行 `ruff`（后端）或 `eslint` / `prettier`（前端）确保代码整洁。
