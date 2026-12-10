# 用户账号模块表结构

## user_accounts 表

统一存储普通用户与管理员的账号凭据、基础展示信息、联系方式、账号大类、权限角色及启用状态。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, AUTO_INCREMENT, NOT NULL | 主键 |
| username | VARCHAR(64) | UNIQUE, NOT NULL | 登录用户名（唯一登录标识） |
| password_hash | VARCHAR(255) | NOT NULL | Argon2 密码哈希 |
| nickname | VARCHAR(64) | NOT NULL | 用户昵称（注册/初始化默认取 `username`） |
| avatar_key | VARCHAR(255) | NULL | 头像存储对象键（响应时由存储服务拼装访问 URL） |
| email | VARCHAR(255) | NULL | 联系邮箱（选填，不作登录凭证） |
| phone | VARCHAR(32) | NULL | 联系电话（选填） |
| account_type | VARCHAR(16) | NOT NULL | 账号大类：`user`（普通用户）、`admin`（管理员） |
| role | VARCHAR(32) | NOT NULL | 权限角色：`user`（普通用户）、`admin`（管理员） |
| status | VARCHAR(16) | NOT NULL, DEFAULT `'active'` | 账号状态：`active`（启用）、`disabled`（禁用） |
| last_login_at | DATETIME | NULL | 最近登录时间（UTC） |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| uq_user_accounts_username | 唯一 | username | 登录按用户名精确查询，同时防止重复注册 |
| ix_user_accounts_account_type_status | 普通 | account_type, status | 管理端用户列表按账号大类与启用状态组合筛选 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| 1:N | auth_sessions | id -> auth_sessions.account_id | 一个账号可拥有多条认证会话记录 |

**建表 SQL**

```sql
CREATE TABLE user_accounts (
    id INTEGER NOT NULL,
    username VARCHAR(64) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nickname VARCHAR(64) NOT NULL,
    avatar_key VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(32),
    account_type VARCHAR(16) NOT NULL,
    role VARCHAR(32) NOT NULL,
    status VARCHAR(16) DEFAULT 'active' NOT NULL,
    last_login_at DATETIME,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_user_accounts PRIMARY KEY (id),
    CONSTRAINT uq_user_accounts_username UNIQUE (username)
);

CREATE INDEX ix_user_accounts_account_type_status ON user_accounts (account_type, status);
```
