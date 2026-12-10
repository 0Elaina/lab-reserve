# 认证模块表结构

## auth_sessions 表

存储账号的 Refresh Token 持久化会话状态，不保存任何令牌原文，通过会话主键 `id`（即 JWT `sid`）与 `refresh_jti` 支持令牌轮转、重放检测自动吊销及登出/批量踢下线。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | VARCHAR(32) | PK, NOT NULL | 会话主键（32 位小写 UUIDv7，写入 Refresh Token 的 `sid`） |
| account_id | INTEGER | FK, NOT NULL | 所属账号 ID，关联 `user_accounts.id`（`ON DELETE CASCADE`） |
| refresh_jti | VARCHAR(32) | UNIQUE, NOT NULL | 当前有效 Refresh Token 的 `jti`（32 位小写 UUIDv7） |
| expires_at | DATETIME | NOT NULL | 当前会话过期时间（UTC） |
| revoked_at | DATETIME | NULL | 会话吊销时间（UTC），为空表示活跃 |
| created_at | DATETIME | NOT NULL | 会话创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 会话更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| uq_auth_sessions_refresh_jti | 唯一 | refresh_jti | 保证刷新令牌唯一标识全表不重复 |
| ix_auth_sessions_account_id | 普通 | account_id | 修改密码或禁用账号时按账号 ID 批量吊销全部活跃会话 |
| ix_auth_sessions_expires_at | 普通 | expires_at | 定期按过期时间扫描清理已过期的历史会话记录 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| N:1 | user_accounts | account_id -> user_accounts.id | 一个账号可存在多条多端登录会话，账号删除时级联删除会话 |

**建表 SQL**

```sql
CREATE TABLE auth_sessions (
    id VARCHAR(32) NOT NULL,
    account_id INTEGER NOT NULL,
    refresh_jti VARCHAR(32) NOT NULL,
    expires_at DATETIME NOT NULL,
    revoked_at DATETIME,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_auth_sessions PRIMARY KEY (id),
    CONSTRAINT uq_auth_sessions_refresh_jti UNIQUE (refresh_jti),
    CONSTRAINT fk_auth_sessions_account_id_user_accounts FOREIGN KEY (account_id) REFERENCES user_accounts (id) ON DELETE CASCADE
);

CREATE INDEX ix_auth_sessions_account_id ON auth_sessions (account_id);
CREATE INDEX ix_auth_sessions_expires_at ON auth_sessions (expires_at);
```
