# 用户与认证模块表设计

## user_accounts 表

存储系统全部普通用户与管理员账号凭证、身份类型、角色状态及基础资料。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| --- | --- | --- | --- |
| id | INTEGER | PK, AUTO_INCREMENT | 主键（对外响应体显式转字符串） |
| username | VARCHAR(64) | UNIQUE, NOT NULL | 登录用户名（业务上限 32，数据库放宽兜底） |
| password_hash | VARCHAR(255) | NOT NULL | Argon2id 密码哈希 |
| nickname | VARCHAR(128) | NOT NULL | 显示昵称，注册未传默认取用户名 |
| avatar | VARCHAR(512) | NULL | 头像相对路径或访问地址 |
| email | VARCHAR(255) | NULL | 联系邮箱 |
| phone | VARCHAR(32) | NULL | 联系电话 |
| account_type | VARCHAR(32) | NOT NULL | 账号类型：`user`=用户端账号，`admin`=管理端账号 |
| role | VARCHAR(32) | NOT NULL | 账号角色（归属 account_type）：`user`=普通用户，`admin`=管理员 |
| status | VARCHAR(32) | NOT NULL | 账号状态：`active`=正常，`disabled`=禁用 |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| --- | --- | --- | --- |
| pk_user_accounts | 主键 | id | 鉴权回查当前用户、外键关联与资料更新 |
| uq_user_accounts_username | 唯一 | username | 登录按用户名精确查询 + 防止重复注册 |

**关系**

| 关系 | 目标表 | 外键字段 | 说明 |
| --- | --- | --- | --- |
| 1:N | auth_sessions | auth_sessions.account_id | 一个账号可持有多个并发登录会话 |

**建表 SQL**

```sql
CREATE TABLE user_accounts (
    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    username VARCHAR(64) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(128) NOT NULL,
    avatar VARCHAR(512),
    email VARCHAR(255),
    phone VARCHAR(32),
    account_type VARCHAR(32) NOT NULL,
    role VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_user_accounts PRIMARY KEY (id),
    CONSTRAINT uq_user_accounts_username UNIQUE (username)
);
```

## auth_sessions 表

存储已签发刷新令牌的会话标识（仅存 `jti`，不存令牌原文），用于多端刷新校验、单端登出与全端吊销。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| --- | --- | --- | --- |
| id | INTEGER | PK, AUTO_INCREMENT | 主键 |
| account_id | INTEGER | FK, NOT NULL | 关联 `user_accounts.id`，账号删除时级联删除 |
| refresh_jti | VARCHAR(36) | UNIQUE, NOT NULL | 刷新令牌唯一标识（36 位 UUIDv7，不存令牌值） |
| expires_at | DATETIME | NOT NULL | 会话过期时间（UTC） |
| revoked_at | DATETIME | NULL | 会话撤销时间（UTC），为空表示有效 |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| --- | --- | --- | --- |
| pk_auth_sessions | 主键 | id | 主键定位 |
| uq_auth_sessions_refresh_jti | 唯一 | refresh_jti | 刷新令牌与单端登出时按 `jti` 精确检索会话 |
| ix_auth_sessions_account_id | 普通 | account_id | 改密或禁用账号时按 `account_id` 批量撤销全部会话 |

**关系**

| 关系 | 目标表 | 外键字段 | 说明 |
| --- | --- | --- | --- |
| N:1 | user_accounts | account_id | 会话归属的用户账号（`ON DELETE CASCADE`） |

**建表 SQL**

```sql
CREATE TABLE auth_sessions (
    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL,
    refresh_jti VARCHAR(36) NOT NULL,
    expires_at DATETIME NOT NULL,
    revoked_at DATETIME,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_auth_sessions PRIMARY KEY (id),
    CONSTRAINT fk_auth_sessions_account_id_user_accounts FOREIGN KEY (account_id) REFERENCES user_accounts (id) ON DELETE CASCADE,
    CONSTRAINT uq_auth_sessions_refresh_jti UNIQUE (refresh_jti)
);

CREATE INDEX ix_auth_sessions_account_id ON auth_sessions (account_id);
```
