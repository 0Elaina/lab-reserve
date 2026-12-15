# 实验室模块表结构

## lab_categories 表

存储实验室分类基础信息与排序权重，供实验室归类与 C/B 端筛选使用。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, NOT NULL | 自增主键 |
| name | VARCHAR(64) | UNIQUE, NOT NULL | 分类名称（全表唯一） |
| description | VARCHAR(255) | NULL | 分类说明 |
| sort_order | INTEGER | NOT NULL, DEFAULT `0` | 排序权重（升序排列） |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| uq_lab_categories_name | 唯一 | name | 防止重复创建同名分类并支持按名称精确查重 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| 1:N | labs | id -> labs.category_id | 一个分类下可归属多个实验室（`ON DELETE RESTRICT` 防止误删在用分类） |

**建表 SQL**

```sql
CREATE TABLE lab_categories (
    id INTEGER NOT NULL,
    name VARCHAR(64) NOT NULL,
    description VARCHAR(255),
    sort_order INTEGER DEFAULT '0' NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT pk_lab_categories PRIMARY KEY (id),
    CONSTRAINT uq_lab_categories_name UNIQUE (name)
);
```

## labs 表

存储实验室基础信息、所属分类、容纳人数、封面图对象键及开放状态。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, NOT NULL | 自增主键 |
| category_id | INTEGER | FK, NOT NULL | 所属分类 ID，关联 `lab_categories.id`（`ON DELETE RESTRICT`） |
| name | VARCHAR(100) | UNIQUE, NOT NULL | 实验室名称（全表唯一） |
| location | VARCHAR(128) | NOT NULL | 实验室位置 |
| capacity | INTEGER | NOT NULL, CHECK(`capacity > 0`) | 容纳人数（必须大于 0） |
| description | TEXT | NULL | 实验室简介与设备用途说明 |
| cover_key | VARCHAR(255) | NULL | 封面图存储对象键（响应时由存储服务拼装访问 URL） |
| status | VARCHAR(16) | NOT NULL, DEFAULT `'available'` | 实验室状态：`available`（开放可约）、`maintenance`（维护中）、`disabled`（已停用/对 C 端隐藏） |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| uq_labs_name | 唯一 | name | 防止重复创建同名实验室 |
| ix_labs_category_id_status | 普通 | category_id, status | 按分类与状态组合筛选实验室列表，以及删除分类前检查关联实验室 |
| ix_labs_status_capacity | 普通 | status, capacity | C 端列表与 AI 助手按状态和最小容纳人数筛选可用实验室 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| N:1 | lab_categories | category_id -> lab_categories.id | 实验室必须归属一个有效分类 |
| 1:N | lab_open_hours | id -> lab_open_hours.lab_id | 一个实验室可配置多条周开放时间规则，删除实验室时级联清理 |

**建表 SQL**

```sql
CREATE TABLE labs (
    id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(128) NOT NULL,
    capacity INTEGER NOT NULL,
    description TEXT,
    cover_key VARCHAR(255),
    status VARCHAR(16) DEFAULT 'available' NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT ck_labs_capacity_positive CHECK (capacity > 0),
    CONSTRAINT fk_labs_category_id_lab_categories FOREIGN KEY (category_id) REFERENCES lab_categories (id) ON DELETE RESTRICT,
    CONSTRAINT pk_labs PRIMARY KEY (id),
    CONSTRAINT uq_labs_name UNIQUE (name)
);

CREATE INDEX ix_labs_category_id_status ON labs (category_id, status);
CREATE INDEX ix_labs_status_capacity ON labs (status, capacity);
```

## lab_open_hours 表

存储实验室按周重复的每日开放时间段规则，支持单日多段（如上午/下午分段开放）。

**字段**

| 字段名 | 类型 | 约束(PK/FK/UNIQUE/NOT NULL/DEFAULT) | 说明（枚举须写全映射） |
| ------ | ---- | ----------------------------------- | ---------------------- |
| id | INTEGER | PK, NOT NULL | 自增主键 |
| lab_id | INTEGER | FK, NOT NULL | 所属实验室 ID，关联 `labs.id`（`ON DELETE CASCADE`） |
| day_of_week | INTEGER | NOT NULL, CHECK(`1 <= day_of_week <= 7`) | 星期：`1`（周一）、`2`（周二）、`3`（周三）、`4`（周四）、`5`（周五）、`6`（周六）、`7`（周日） |
| open_time | TIME | NOT NULL | 开始开放时间（整分钟精度） |
| close_time | TIME | NOT NULL, CHECK(`open_time < close_time`) | 结束开放时间（晚于 `open_time`） |
| created_at | DATETIME | NOT NULL | 创建时间（UTC） |
| updated_at | DATETIME | NOT NULL | 更新时间（UTC） |

**索引**

| 索引名 | 类型 | 字段 | 理由（必须说明具体查询场景） |
| ------ | ---- | ---- | ---------------------------- |
| ix_lab_open_hours_lab_id_day_of_week | 普通 | lab_id, day_of_week, open_time | 按实验室查询有序开放时段、全量替换开放时间及后续按日期校验可预约时段 |

**关系**

| 关系 | 目标表 | 关联字段 | 说明 |
| ---- | ------ | -------- | ---- |
| N:1 | labs | lab_id -> labs.id | 开放时间规则归属指定实验室，实验室删除时级联删除 |

**建表 SQL**

```sql
CREATE TABLE lab_open_hours (
    id INTEGER NOT NULL,
    lab_id INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    open_time TIME NOT NULL,
    close_time TIME NOT NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT ck_lab_open_hours_day_of_week_range CHECK (day_of_week >= 1 AND day_of_week <= 7),
    CONSTRAINT ck_lab_open_hours_time_range CHECK (open_time < close_time),
    CONSTRAINT fk_lab_open_hours_lab_id_labs FOREIGN KEY (lab_id) REFERENCES labs (id) ON DELETE CASCADE,
    CONSTRAINT pk_lab_open_hours PRIMARY KEY (id)
);

CREATE INDEX ix_lab_open_hours_lab_id_day_of_week ON lab_open_hours (lab_id, day_of_week, open_time);
```
