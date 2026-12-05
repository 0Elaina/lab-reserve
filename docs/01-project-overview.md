# 项目概览

## 1. 项目定位与架构原则

LabReserve（实验室预约管理系统）旨在提供清晰、可靠的实验室资源发布、时段查询、预约申请与审核管理能力，同时满足长期可演进的工程质量标准：

- **前后端彻底分离与多端就绪**：后端仅通过版本化 HTTP JSON 接口对外提供能力，不绑定浏览器专属会话形态，保证当前双 Web 端与未来 Electron / Flutter 客户端共用同一套契约。
- **零外部中间件部署**：持久化基于本地 SQLite，本地静态资源按需直接落在本地存储路径，不依赖 Docker、Redis、MQ 或第三方对象存储。
- **清晰克制**：优先复用框架与成熟生态能力，拒绝空壳分层与过度抽象，同时在仓库与模块边界上按中大型项目标准一次规划到位。

## 2. 技术栈与核心选型依据

### 后端（`backend`）

| 维度 | 选型 | 选型依据 |
| --- | --- | --- |
| 运行时与包管理 | Python 3.12 + `uv` | `uv` 兼具虚拟环境、依赖解析与锁文件管理能力，安装与同步速度显著优于传统工具链。 |
| Web 框架与配置 | FastAPI + Pydantic v2 + `pydantic-settings` + Uvicorn | 原生异步、强类型参数校验与自动 OpenAPI 契约输出，契合多端协作需求。 |
| 数据访问与迁移 | SQLAlchemy 2.x（`AsyncSession` + `aiosqlite`）+ Alembic + SQLite | 对齐 FastAPI 异步范式，未来若需迁移至 PostgreSQL 等服务端数据库，业务与路由签名可平滑过渡。 |
| 认证与密码基础库 | `PyJWT` + `pwdlib[argon2]` | 社区当前维护活跃的主流方案，避开 `python-jose` 停更及 `passlib` 在 Python 3.12+ 上的兼容问题。 |
| 代码质量 | `ruff` | 单工具覆盖 Lint 与格式化，类型提示交由 IDE 实时检查，保持工具链轻量。 |

### 前端（`frontend`）

| 维度 | 选型 | 选型依据 |
| --- | --- | --- |
| 基础与工作区 | React + TypeScript + Vite + `pnpm workspace` | 通过工作区统一管理用户端、管理端及前端共享包，并可无缝承接未来 Electron 客户端复用共享逻辑。 |
| 路由与服务端状态 | React Router v7 + TanStack Query + TanStack Table | React Router v7 资料完备、无额外代码生成心智；TanStack Query 与 Table 分别解决缓存同步与管理端复杂表格需求。 |
| 客户端状态与表单 | Zustand + React Hook Form + Zod（`@hookform/resolvers`） | 区分服务端状态与轻量化本地状态，表单与运行时校验复用同一份 Zod Schema。 |
| 请求层与 UI 配套 | Axios + Tailwind CSS + shadcn/ui + `lucide-react` + `sonner` + `recharts` + `date-fns` | 统一遵循 shadcn/ui 官方生态配套，保证用户端与管理端视觉风格一致且易于定制。 |
| 代码质量 | `ESLint` + `Prettier` | 对 React、TypeScript 与 Tailwind 生态兼容性最稳妥。 |

## 3. 系统逻辑拓扑

以下拓扑展示当前双 Web 端、未来扩展客户端与后端内部模块之间的逻辑依赖方向（跨边界交互均通过显式公开接口或共享包导出完成，禁止跨模块直连内部实现）：

```mermaid
flowchart LR
    subgraph Clients["前端多端容器 (frontend)"]
        Web["用户端 Web (web)"]
        Admin["管理端 Web (admin)"]
        Desktop["桌面端预留 (desktop / Electron)"]
        Mobile["移动端预留 (mobile / Flutter)"]
        Shared["前端共享包 (packages)"]

        Web --> Shared
        Admin --> Shared
        Desktop -.-> Shared
    end

    subgraph Backend["后端服务 (backend / FastAPI)"]
        Router["顶层聚合路由 (router.py /api/v1)"]
        Modules["业务域模块层 (modules: Router -> Service -> ORM)"]
        Common["跨模块公共层 (common: web / utils / orm)"]
        Core["运行时内核与底座 (core: 配置 / 数据库 / 日志 / 存储 / 安全)"]

        Router --> Modules
        Modules --> Common
        Modules --> Core
        Common --> Core
    end

    DB[("SQLite 数据库 (WAL + 外键约束)")]

    Web -->|"HTTP JSON (/api/v1)"| Router
    Admin -->|"HTTP JSON (/api/v1)"| Router
    Desktop -.->|"HTTP JSON (/api/v1)"| Router
    Mobile -.->|"HTTP JSON (/api/v1)"| Router
    Core -->|"AsyncSession (aiosqlite)"| DB
```

### 关键边界约定

1. **双 Web 应用物理隔离与逻辑共享**：用户端与管理端作为独立前端应用构建和部署，互不直接引用彼此源码；跨端通用的接口客户端、基础类型定义、工具函数或通用组件沉淀到前端共享包统一维护。
2. **后端单向依赖与三区隔离**：`core` 仅收敛运行时内核与有状态底座，不反向依赖业务域或公共契约；`common` 按子包组织跨模块复用的 Web 契约、纯函数工具与 ORM 基类（按需创建，不平铺堆砌）；各业务域在 `modules` 内聚并通过顶层 `router.py` 统一挂载，业务域间协作仅通过对方服务层公开能力进行。
3. **跨端契约单一事实源**：所有客户端均面向后端 `/api/v1` 公开契约开发，遵循统一响应信封与错误码约定。

## 4. 我的薄弱模块

暂无明显薄弱项，各模块按统一标准工程深度推进即可。
