# lab-reserve 项目上下文

## 项目简介

实验室预约管理系统，面向普通用户与管理员提供实验室资源管理、预约与冲突检测、数据统计可视化及 AI 预约助手能力。后端以无头化 REST API 与标准 SSE 流式接口对外服务，为后续扩展 Flutter、Electron 等多端客户端保持高可扩展性。

## 技术栈

### 后端（`backend`）

- 运行时与框架：Python 3.12、FastAPI、uv
- 数据与迁移：SQLite、SQLAlchemy 2.0（异步）、aiosqlite、Alembic
- 鉴权与配置：PyJWT、pwdlib[argon2]、pydantic-settings
- AI 编排：LangGraph / LangChain（OpenAI 兼容协议）、标准 SSE 流式输出
- 质量与测试：Ruff、pytest

### 前端（`frontend`）

- 运行时与构建：React、Vite、TypeScript、pnpm
- 路由与 UI：React Router v7、Tailwind CSS、shadcn/ui、Lucide Icons
- 状态、表单与校验：TanStack Query、TanStack Table、Zustand、React Hook Form、Zod
- 请求与图表：Axios（常规接口）、原生 `fetch`（AI SSE 流式）、Recharts
- 代码规范：ESLint、Prettier

## 文档索引

- [01-project-overview.md](docs/01-project-overview.md)：项目概览、技术选型说明、模块职责拓扑与多端扩展定位
- [02-feature-requirements.md](docs/02-feature-requirements.md)：用户端与管理端高层功能需求清单
- [05-engineering-guide.md](docs/05-engineering-guide.md)：开发环境前提、单仓协作约定、代码质量检查与 Git 规则

> 数据库设计（`docs/03-database-design/`）、接口文档（`docs/04-api-design/`）与 AI 详细设计（`docs/06-ai-design.md`）按实现进度在对应模块落地后归档。

## 长期约定

### 仓库与多端架构

- 单仓形态：后端代码置于 `backend`，Web 前端置于 `frontend`，未来新增 Flutter、Electron 等客户端以平级目录扩展。
- Web 端为单一 React 应用，内部按账号与角色隔离用户端和管理端路由及布局。
- 后端作为唯一业务与数据入口，对外提供版本化 REST API（基于 FastAPI OpenAPI 契约）及标准 SSE 流式接口，不耦合 Web 专属机制（如浏览器 Cookie 会话）。
- 后端业务代码按领域垂直切片组织于 `modules` 下，各模块路由由 `api/v1/router.py` 统一聚合挂载；中间件独立维护于 `middleware`；依赖注入优先直接使用 `Annotated[..., Depends(...)]`，减少额外别名包装；不在 `__init__.py` 中做重导出，按具体模块路径直接导入。

### 账号模型与认证

- 区分 `account_type`（账号大类）与 `role`（权限角色）：`account_type` 包含 `admin` 与 `user`；当前 `admin` 下仅 `admin` 角色，`user` 下仅 `user` 角色，后续按需在各自大类下扩展细分角色。
- 开放普通用户自助注册且注册后即时激活，管理员权限由初始化种子或管理员授予，管理员可禁用账号。
- 认证采用双 JWT（短效 Access Token + 长效 Refresh Token），Access Token 统一通过 `Authorization: Bearer <token>` 请求头传输，Refresh Token 用于刷新换取新令牌；服务端鉴权校验账号有效状态与权限角色。

### 文本与文案规范

- 项目面向用户的提示文案、界面文本与错误消息统一使用中文, 标点符号统一使用半角.

### Git 协作规则

- 分支模型：GitHub Flow，以 `main` 作为唯一长期主干；开发前切出短期分支（`feat/*`、`fix/*`、`docs/*`、`chore/*`），验收合并回 `main` 后删除已合并分支。
- 提交格式：Conventional Commits 单行格式 `type(scope): 简短摘要`。
  - `type`：`feat`、`fix`、`docs`、`style`、`refactor`、`test`、`chore`。
  - `scope`：`backend`、`frontend`、`ai`、`docs`、`repo`（未来扩展客户端按端追加，如 `flutter`、`electron`）。
- 提交体量与频率遵循 [AGENTS.md](AGENTS.md) 小步多次提交规范。
- 质量门禁：前期不配置强制 git hook，提交前按模块运行 Ruff、ESLint 与 Prettier 检查。
