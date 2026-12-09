# 项目概览

## 1. 定位与目标

`lab-reserve` 是一套前后端分离的实验室预约管理系统，覆盖普通用户的实验室查询、预约与 AI 辅助预约流程，以及管理员对用户、实验室、预约审核与运营数据的统一管理。

系统在架构上以无头化后端为核心，首期交付 Web 端（用户端与管理端合一），同时保持契约、鉴权与流式协议的多端中立性，便于后续接入 Flutter（移动端）与 Electron（桌面端）客户端。

## 2. 技术栈选型

### 后端（`backend`）

| 维度 | 选型 | 选型依据 |
| ---- | ---- | -------- |
| 语言与包管理 | Python 3.12 + uv | 现代类型标注支持完善，uv 依赖解析与环境管理速度快 |
| Web 框架 | FastAPI | 原生异步、基于 Pydantic v2 自动生成 OpenAPI 契约，便于多端对接 |
| 数据库与 ORM | SQLite + SQLAlchemy 2.0（异步）+ aiosqlite + Alembic | 本地部署轻量，标准异步 ORM 与迁移工具保障后续向 PostgreSQL 等数据库平滑迁移 |
| 认证与安全 | PyJWT + pwdlib[argon2] | Python 3.12 下维护活跃的标准方案，替代已停滞的 `python-jose` 与 `passlib` |
| 配置管理 | pydantic-settings | 统一声明式读取与校验环境变量 |
| AI 编排 | LangGraph / LangChain + OpenAI 兼容协议 + SSE | 支持工具调用与后续多 Agent 扩展；通过 OpenAI 兼容协议解耦具体模型供应商 |
| 检查与测试 | Ruff + pytest | 单工具覆盖 lint 与格式化，测试生态标准 |

### Web 前端（`frontend`）

| 维度 | 选型 | 选型依据 |
| ---- | ---- | -------- |
| 框架与构建 | React + TypeScript + Vite + pnpm | 生态成熟、构建与热更新快，便于后续与 Electron 桌面端复用 |
| 路由与样式 | React Router v7 + Tailwind CSS + shadcn/ui + Lucide Icons | 路由体系成熟，shadcn/ui 与 Tailwind 原生一致，便于统一用户端与管理端视觉风格 |
| 状态与表格 | TanStack Query + TanStack Table + Zustand | 服务端状态与客户端全局状态职责分离，表格能力覆盖管理端列表需求 |
| 表单与校验 | React Hook Form + Zod | 统一声明式表单校验与类型推导 |
| 网络请求 | Axios + 原生 `fetch` | Axios 负责常规 REST 请求与拦截器；原生 `fetch` 负责消费 AI 助手的 SSE 流式响应 |
| 数据可视化 | Recharts | React 组件化风格，与 shadcn/ui 视觉体系自然衔接 |
| 代码规范 | ESLint + Prettier | 统一代码质量与格式风格 |

## 3. 模块拓扑与依赖方向

```mermaid
flowchart TD
    subgraph Clients["多端客户端"]
        WebUser["Web 用户端 (frontend)"]
        WebAdmin["Web 管理端 (frontend)"]
        FutureClient["未来扩展端 (Flutter / Electron)"]
    end

    subgraph Backend["FastAPI 后端服务 (backend)"]
        API["REST API 与 SSE 接口层"]
        Auth["认证与权限模块"]
        User["用户管理模块"]
        Lab["实验室与开放时间模块"]
        Reservation["预约与冲突检测模块"]
        Analytics["数据统计模块"]
        AI["AI 预约助手模块 (LangGraph / LangChain)"]
    end

    subgraph Infra["外部依赖与存储"]
        SQLite[("SQLite (SQLAlchemy 2.0)")]
        LLM["OpenAI 兼容模型服务"]
    end

    WebUser --> API
    WebAdmin --> API
    FutureClient -.-> API

    API --> Auth
    API --> User
    API --> Lab
    API --> Reservation
    API --> Analytics
    API --> AI

    Reservation --> Lab
    Reservation --> User
    Analytics --> Lab
    Analytics --> Reservation
    AI --> Lab
    AI --> Reservation
    AI --> LLM

    Auth --> User
    User --> SQLite
    Lab --> SQLite
    Reservation --> SQLite
    Analytics --> SQLite
```

## 4. 多端扩展设计原则

- **协议中立**：后端所有业务能力通过版本化 REST API 暴露，AI 对话通过标准 SSE 推送，避免任何仅适用于浏览器的会话或渲染假设。
- **单一认证通道**：全端统一使用 `Authorization: Bearer <token>` 传递 JWT，消除 Cookie 跨域与原生客户端兼容差异。
- **契约驱动**：以 FastAPI 生成的 OpenAPI Schema 作为各端对接基准，保证 Web 与后续 Flutter、Electron 客户端共享一致的接口语义。
- **前后端职责边界**：业务校验、权限判定、时间冲突检测与 AI 工具编排全部收口于后端，前端仅承担交互呈现、表单体验校验与状态管理。
