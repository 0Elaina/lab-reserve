# 工程指南

本文档记录开发环境前提、单仓协作约定、质量检查方式与 Git 流程。本地启动命令、监听端口与环境变量清单将在后端与前端脚手架初始化后补充。

## 1. 环境前提

- 后端：Python 3.12、`uv`
- 前端：Node.js（LTS）、`pnpm`
- 版本控制：Git

## 2. 单仓模块定位

- `backend`：FastAPI 后端服务，独立维护 Python 虚拟环境、依赖声明与数据库迁移。
- `frontend`：Web 前端单应用，同时承载用户端与管理端，独立维护 Node 依赖与构建配置。
- `docs`：项目长期文档，与代码职责分离，仅记录稳定的架构、需求、契约与工程事实。
- 未来引入 Flutter、Electron 等客户端时，作为与 `backend`、`frontend` 平级的独立客户端单元接入，统一对接后端 OpenAPI 契约。

## 3. 代码质量与格式化约定

- 后端使用 `Ruff` 统一负责静态检查与代码格式化，测试使用 `pytest`。
- 前端使用 `ESLint` 负责静态检查，`Prettier` 负责代码格式化，配合 TypeScript 编译校验类型。
- 前期不配置强制 git hook，提交前在对应子项目内主动执行检查与格式化。

## 4. Git 协作规范

### 分支模型（GitHub Flow）

- `main` 为唯一长期主干分支，保持随时可运行与文档一致。
- 所有开发均从最新 `main` 切出短期工作分支：
  - `feat/<简短主题>`：新功能开发
  - `fix/<简短主题>`：缺陷修复
  - `docs/<简短主题>`：文档补充或修订
  - `chore/<简短主题>`：脚手架、依赖、配置与工程调整
- 改动经 Review 与运行验证通过并合并回 `main` 后，删除已完成的短期分支。

### 提交信息规范

采用 Conventional Commits 单行格式：

```text
type(scope): 简短摘要
```

- `type`：`feat`、`fix`、`docs`、`style`、`refactor`、`test`、`chore`。
- `scope`：按单仓职责固定取值 `backend`、`frontend`、`ai`、`docs`、`repo`（后续新增客户端按端扩展，如 `flutter`、`electron`）。
- 遵循小步多次提交原则：单次提交聚焦单一独立职责，避免跨职责大块堆积。

## 5. 本地启动、端口与环境变量

### 后端（`backend`）

- 环境变量模板：参照 `backend/.env.example` 创建本地 `backend/.env`（配置应用参数、CORS、SQLite 路径、双 JWT 参数、初始管理员账号、OpenAI 兼容 LLM 参数与滚动日志参数）。
- 数据库迁移与初始管理员种子（在 `backend` 目录执行）：
  - 生成迁移：`uv run alembic revision --autogenerate -m "<说明>"`
  - 执行迁移：`uv run alembic upgrade head`
  - 初始化管理员（幂等）：`uv run python -m lab_reserve.scripts.seed_admin`
- 启动命令（在 `backend` 目录执行，默认端口 `8000`）：
  - `uv run uvicorn lab_reserve.main:app --reload`
- 常用检查命令（在 `backend` 目录执行）：
  - 代码检查：`uv run ruff check src/ alembic/`
  - 格式化：`uv run ruff format src/ alembic/`
  - 健康检查：`GET http://127.0.0.1:8000/health`（`DEBUG=true` 时 OpenAPI 文档位于 `/docs`）

### 前端（`frontend`）

> 待 `frontend` 脚手架初始化后补充启动命令、端口与环境变量说明。
