# 预约模块表结构

## reservations 表

存储用户提交的实验室预约申请记录、时间区间、使用人数及当前决策状态。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, NOT NULL | 自增主键 |
| lab_id | INTEGER | FK, NOT NULL | 所属实验室 ID，关联 `labs.id`（`ON DELETE RESTRICT`，防止误删已有预约的实验室） |
| user_id | INTEGER | FK, NOT NULL | 预约用户 ID，关联 `user_accounts.id`（`ON DELETE RESTRICT`） |
| start_time | DATETIME | NOT NULL | 预约开始时间（UTC） |
| end_time | DATETIME | NOT NULL, CHECK(`start_time < end_time`) | 预约结束时间（UTC，晚于 `start_time`） |
| attendee_count | INTEGER | NOT NULL, CHECK(`attendee_count > 0`) | 使用人数（必须大于 0） |
| purpose | VARCHAR(500) | NOT NULL | 预约用途说明 |
| status | VARCHAR(16) | NOT NULL, DEFAULT `'pending'` | 预约状态：`pending`（待审核）、`approved`（已通过）、`rejected`（已驳回）、`cancelled`（已取消） |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| ix_reservations_lab_id_status_time | 普通 | lab_id, status, start_time, end_time | 提交/审核时的实验室时段冲突检测、按日查询实验室已占用区间及实验室利用率统计 |
| ix_reservations_user_id_status_end_time | 普通 | user_id, status, end_time | C 端查询本人预约列表及提交前统计用户当前有效占位预约数量 |
| ix_reservations_status_start_time | 普通 | status, start_time | 管理端按状态（如待审核）与时间范围筛选全局预约列表及趋势聚合统计 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| N:1 | labs | lab_id -> labs.id | 每条预约归属一个实验室，`ON DELETE RESTRICT` 保护关联记录 |
| N:1 | user_accounts | user_id -> user_accounts.id | 每条预约归属一个普通用户账号 |
| 1:N | reservation_logs | id -> reservation_logs.reservation_id | 每条预约包含多条状态变更流水记录，删除预约时级联清理 |

**建表 SQL**

```sql
CREATE TABLE reservations (
    id INTEGER NOT NULL,
    lab_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    attendee_count INTEGER NOT NULL,
    purpose VARCHAR(500) NOT NULL,
    status VARCHAR(16) DEFAULT 'pending' NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_reservations PRIMARY KEY (id),
    CONSTRAINT ck_reservations_attendee_count_positive CHECK (attendee_count > 0),
    CONSTRAINT ck_reservations_time_range CHECK (start_time < end_time),
    CONSTRAINT fk_reservations_lab_id_labs FOREIGN KEY (lab_id) REFERENCES labs (id) ON DELETE RESTRICT,
    CONSTRAINT fk_reservations_user_id_user_accounts FOREIGN KEY (user_id) REFERENCES user_accounts (id) ON DELETE RESTRICT
);

CREATE INDEX ix_reservations_lab_id_status_time ON reservations (lab_id, status, start_time, end_time);
CREATE INDEX ix_reservations_status_start_time ON reservations (status, start_time);
CREATE INDEX ix_reservations_user_id_status_end_time ON reservations (user_id, status, end_time);
```

## reservation_logs 表

存储预约全生命周期的状态变更流水记录，支撑详情页时间线追溯与管理端审计。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, NOT NULL | 自增主键 |
| reservation_id | INTEGER | FK, NOT NULL | 所属预约 ID，关联 `reservations.id`（`ON DELETE CASCADE`） |
| action | VARCHAR(32) | NOT NULL | 变更动作：`submit`（用户提交）、`approve`（审核通过）、`reject`（审核驳回）、`cancel_by_user`（用户取消）、`cancel_by_admin`（管理端取消） |
| from_status | VARCHAR(16) | NULL | 变更前状态（首次提交为 `NULL`，取值同 `reservations.status`） |
| to_status | VARCHAR(16) | NOT NULL | 变更后状态（取值同 `reservations.status`） |
| operator_id | INTEGER | FK, NOT NULL | 操作人账号 ID，关联 `user_accounts.id`（`ON DELETE RESTRICT`） |
| operator_type | VARCHAR(16) | NOT NULL | 操作人账号大类：`user`（普通用户）、`admin`（管理员） |
| remark | VARCHAR(500) | NULL | 审核意见或取消原因 |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| ix_reservation_logs_reservation_id_created_at | 普通 | reservation_id, created_at | 按时间正序查询单条预约的完整状态变更流水 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| N:1 | reservations | reservation_id -> reservations.id | 状态流水归属指定预约，预约删除时级联删除 |
| N:1 | user_accounts | operator_id -> user_accounts.id | 记录执行本次状态变更的用户或管理员账号 |

**建表 SQL**

```sql
CREATE TABLE reservation_logs (
    id INTEGER NOT NULL,
    reservation_id INTEGER NOT NULL,
    action VARCHAR(32) NOT NULL,
    from_status VARCHAR(16),
    to_status VARCHAR(16) NOT NULL,
    operator_id INTEGER NOT NULL,
    operator_type VARCHAR(16) NOT NULL,
    remark VARCHAR(500),
    created_at DATETIME NOT NULL,
    CONSTRAINT pk_reservation_logs PRIMARY KEY (id),
    CONSTRAINT fk_reservation_logs_operator_id_user_accounts FOREIGN KEY (operator_id) REFERENCES user_accounts (id) ON DELETE RESTRICT,
    CONSTRAINT fk_reservation_logs_reservation_id_reservations FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
);

CREATE INDEX ix_reservation_logs_reservation_id_created_at ON reservation_logs (reservation_id, created_at);
```
