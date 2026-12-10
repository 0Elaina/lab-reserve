# 数据库与建表通用约定

## 1. 引擎与运行时配置

- 当前使用 SQLite（`aiosqlite` 异步驱动）+ SQLAlchemy 2.0 + Alembic，保持标准 ORM 与迁移写法以便后续平滑迁移至 PostgreSQL。
- SQLite 连接初始化时开启：`PRAGMA foreign_keys=ON`、`PRAGMA journal_mode=WAL`、`PRAGMA busy_timeout=5000`。
- Alembic 在 SQLite 下启用 `render_as_batch=True` 与 `compare_type=True`，并通过 `post_write_hooks` 自动运行 Ruff 检查与格式化。

## 2. 主键与外键约定

- **业务表主键**：统一使用自增整数主键 `INTEGER PRIMARY KEY`（SQLite 原生隐式自增，不额外声明 `AUTOINCREMENT` 关键字，符合 SQLite 官方性能建议；迁移至 PostgreSQL 时对应自增整型主键）。
- **会话表主键**：`auth_sessions.id` 会写入 Refresh Token 的 `sid` Claim，使用 32 位小写 UUIDv7 字符串（`VARCHAR(32)`），避免暴露全站会话量。
- **外键约束**：显式声明外键与删除策略（如 `ON DELETE CASCADE`），不使用隐式逻辑关联替代数据完整性约束。

## 3. 约束与索引命名约定

SQLAlchemy `MetaData` 统一配置以下命名模板（见 `core/database.py`）：

| 类型 | 命名模板 | 示例 |
| ---- | -------- | ---- |
| 主键 | `pk_%(table_name)s` | `pk_user_accounts` |
| 唯一约束 | `uq_%(table_name)s_%(column_0_name)s` | `uq_user_accounts_username` |
| 外键 | `fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s` | `fk_auth_sessions_account_id_user_accounts` |
| 普通索引 | `ix_%(column_0_label)s`（联合索引显式命名 `ix_<表名>_<字段组合>`） | `ix_user_accounts_account_type_status` |
| 检查约束 | `ck_%(table_name)s_%(constraint_name)s` | `ck_reservations_time_range` |

## 4. 枚举、时间与字段注释约定

- **枚举存储**：统一采用语义化小写短字符串 `VARCHAR` + Python `StrEnum`，不使用数据库原生 `ENUM` 类型，便于后续平滑扩展枚举值。
- **时间字段**：全部时间统一使用 UTC，ORM 层使用 `core/database.py` 中的 `UTCDateTime`（写入校验必须带时区，SQLite 存无偏移 UTC ISO 时间，读回自动补全 `tzinfo=UTC`），Alembic 迁移通过 `render_item` 统一渲染为 `sa.DateTime(timezone=True)`。
- **字段注释**：ORM/SQL `comment` 仅写简明语义并使用半角符号，不写字符串枚举取值与业务规则（仅整数编码枚举注明映射）。
- **长度边界**：数据库字段长度可适度宽于业务校验上限（例如 `username` 校验上限 32、库列 `VARCHAR(64)`），为演进留出余量。
