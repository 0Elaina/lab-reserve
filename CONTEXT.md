# LabReserve 项目上下文

## 项目简介

LabReserve 是一个前后端分离的实验室预约管理系统，面向普通用户与管理员两类角色，覆盖账号管理、实验室信息与开放时间管理、可预约时段查询、预约申请与审核冲突检测，以及后台数据统计仪表盘。

项目采用单仓（Monorepo）多端友好架构，首期交付后端服务与双 Web 端（用户端 + 管理端），并预留桌面端（Electron）与移动端（Flutter）的平滑扩展边界。运行不依赖 Docker、Redis、消息队列或外部对象存储中间件。

## 技术栈

### 后端
- **语言与环境**：Python 3.12 + `uv`
- **Web 与校验**：FastAPI + Pydantic v2 + `pydantic-settings` + Uvicorn
- **数据层**：SQLAlchemy 2.x（异步 `AsyncSession` + `aiosqlite`）+ Alembic + SQLite + `fastapi-pagination`
- **安全基础库**：`PyJWT` + `pwdlib[argon2]` + `uuid-utils`
- **代码质量**：`ruff`（Lint + Format）

### 前端
- **语言与工程**：React + TypeScript + Vite + `pnpm`（`pnpm workspace`）
- **样式与组件**：Tailwind CSS + shadcn/ui + `lucide-react` + `sonner` + `recharts`
- **路由与状态**：React Router v7 + TanStack Query + TanStack Table + Zustand
- **请求、表单与日期**：Axios + Zod + React Hook Form + `@hookform/resolvers` + `date-fns`
- **代码质量**：`ESLint` + `Prettier`

## 文档索引

- [项目概览](docs/01-project-overview.md)：项目定位、技术选型依据、系统逻辑拓扑与学习关注点。
- [功能需求清单](docs/02-feature-requirements.md)：核心业务能力范围总览（只列需求，不记进度）。
- [工程与协作指南](docs/05-engineering-guide.md)：区域职责边界、本地运行与端口规划、环境变量来源、质量命令与完整 Git 协作规范。
- 数据库设计文档与接口设计文档遵循「文档不先行于实现」原则，在对应模块建表或确认接口后归档至 `docs/03-database-design/` 与 `docs/04-api-design/`。

## 长期有效的架构与工程约定

1. **Monorepo 区域划分**：顶层分为后端区域（`backend`）、前端多端容器（`frontend`，内含用户端 `web`、管理端 `admin` 与前端共享包 `packages`，未来平级接入 `desktop` / `mobile`）及文档区域（`docs`）。
2. **后端职责边界与模块化单体**：顶层划分为 `core`（运行时内核与有状态底座：配置、数据库、日志、本地存储、安全原语）、`common`（按子包归类跨模块复用能力：`common/web` 放响应/异常/分页/中间件，`common/utils` 放纯函数工具，按需扩展 `common/orm`）与 `modules`（按业务域内聚，域内采用类封装 `Router → Service → Repo → ORM` 并由 `dependencies.py` 组装，单文件控制精简、超过约 300 行按职责拆分）；各业务域路由在顶层 `router.py` 统一聚合挂载。
3. **跨端 API 协议基线**：接口统一挂载 `/api/v1` 前缀；成功响应采用统一信封 `{ "code": "SUCCESS", "message": "响应成功", "data": ... }` 配合标准 HTTP 状态码；错误响应返回对应 HTTP 4xx/5xx 状态码、全大写下划线错误码及 `data: null`。
4. **SQLite 引擎运行基线**：数据库引擎连接初始化开启外键约束（`foreign_keys=ON`）、WAL 日志模式（`journal_mode=WAL`）与锁等待超时（`busy_timeout=5000`）。
5. **文档职责边界**：文档只记录长期稳定的架构、契约、需求与工程事实，不维护文件树，不记录任务进度流水账。
6. **Git 协作基线**：采用 GitHub Flow（唯一长期分支 `main` + 短生命周期 `feat/*` / `fix/*` / `docs/*` / `chore/*` / `refactor/*`），合回 `main` 使用 `git merge --no-ff`；提交遵循 Conventional Commits 中文摘要（`type(scope): 简短摘要`），不配置本地 Git Hooks。
7. **代码注释、日志与 OpenAPI 规范**：每个超过 3 行的函数或方法至少包含一条中文函数级注释，关键路径记录必要中文日志，文案统一不加句号、不加序号；源码文件顶部不写文件头注释或模块级文档字符串；OpenAPI 路由仅使用中文 `tags` 与简短中文 `summary`，不堆砌冗余 `description` 与字段描述；SQLAlchemy 异步会话统一命名为 `session` / `get_db_session`，与认证会话 `auth_session` 明确区分。
