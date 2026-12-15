# 预约模块 API

## GET /api/v1/labs/{lab_id}/availability

公开查询指定实验室在某业务自然日的开放区间、脱敏已占用区间及可预约区间（`disabled` 状态实验室返回 `LAB_NOT_FOUND`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |
| date | string | query | ✅ | 查询日期（`YYYY-MM-DD`，按服务端 `APP_TIMEZONE` 业务时区解析） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "lab_id": "1",
    "lab_status": "available",
    "date": "2026-12-20",
    "timezone": "Asia/Shanghai",
    "slot_minutes": 30,
    "open_ranges": [
      {
        "start_time": "2026-12-20T08:00:00+08:00",
        "end_time": "2026-12-20T18:00:00+08:00"
      }
    ],
    "occupied_ranges": [
      {
        "start_time": "2026-12-20T10:00:00+08:00",
        "end_time": "2026-12-20T12:00:00+08:00",
        "status": "approved"
      }
    ],
    "available_ranges": [
      {
        "start_time": "2026-12-20T08:00:00+08:00",
        "end_time": "2026-12-20T10:00:00+08:00"
      },
      {
        "start_time": "2026-12-20T12:00:00+08:00",
        "end_time": "2026-12-20T18:00:00+08:00"
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 404 | LAB_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## POST /api/v1/reservations

普通用户提交实验室预约申请，实时校验开放时段、人数容量、用户有效预约上限与时段冲突，返回新建主键 ID。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `user` 账号大类） |
| lab_id | integer | body | ✅ | 实验室主键 ID（`>= 1`） |
| start_time | string | body | ✅ | 预约开始时间（须带时区的 ISO 8601 时间，晚于当前时间，按步长对齐且不跨业务自然日） |
| end_time | string | body | ✅ | 预约结束时间（须带时区的 ISO 8601 时间，晚于 `start_time` 且满足时长约束） |
| attendee_count | integer | body | ✅ | 使用人数（1~1000，且不超过实验室 `capacity`） |
| purpose | string | body | ✅ | 预约用途说明，自动去首尾空白，1~200 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | EXCEEDS_LAB_CAPACITY |
| 400 | INVALID_RESERVATION_TIME |
| 400 | LAB_UNAVAILABLE |
| 400 | OUTSIDE_OPEN_HOURS |
| 400 | RESERVATION_LIMIT_EXCEEDED |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 403 | FORBIDDEN |
| 404 | LAB_NOT_FOUND |
| 404 | USER_NOT_FOUND |
| 409 | RESERVATION_CONFLICT |
| 422 | VALIDATION_ERROR |

## GET /api/v1/reservations

普通用户分页查询本人预约记录，按创建时间与主键倒序排列。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `user` 账号大类） |
| page | integer | query | ❌ | 页码，从 `1` 开始，默认 `1` |
| page_size | integer | query | ❌ | 每页条数，1~100，默认 `20` |
| status | string | query | ❌ | 状态筛选：`pending`（待审核）、`approved`（已通过）、`rejected`（已驳回）、`cancelled`（已取消） |
| lab_id | integer | query | ❌ | 实验室 ID 筛选（`>= 1`） |
| start_from | string | query | ❌ | 时间范围下界（带时区 ISO 8601，匹配 `end_time > start_from`） |
| end_to | string | query | ❌ | 时间范围上界（带时区 ISO 8601，匹配 `start_time < end_to`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "1",
        "lab_id": "1",
        "lab_name": "AI 综合实验室 A301",
        "lab_location": "实验楼 A 座 301",
        "start_time": "2026-12-20T02:00:00Z",
        "end_time": "2026-12-20T04:00:00Z",
        "attendee_count": 10,
        "purpose": "深度学习模型训练实验",
        "status": "pending",
        "created_at": "2026-12-15T06:00:00Z",
        "updated_at": "2026-12-15T06:00:00Z"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## GET /api/v1/reservations/{reservation_id}

普通用户查看本人单条预约详情及按时间正序排列的状态变更记录。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `user` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "lab_id": "1",
    "lab_name": "AI 综合实验室 A301",
    "lab_location": "实验楼 A 座 301",
    "start_time": "2026-12-20T02:00:00Z",
    "end_time": "2026-12-20T04:00:00Z",
    "attendee_count": 10,
    "purpose": "深度学习模型训练实验",
    "status": "approved",
    "created_at": "2026-12-15T06:00:00Z",
    "updated_at": "2026-12-15T06:10:00Z",
    "logs": [
      {
        "id": "1",
        "action": "submit",
        "from_status": null,
        "to_status": "pending",
        "operator_id": "2",
        "operator_type": "user",
        "operator_name": "张三",
        "remark": null,
        "created_at": "2026-12-15T06:00:00Z"
      },
      {
        "id": "2",
        "action": "approve",
        "from_status": "pending",
        "to_status": "approved",
        "operator_id": "1",
        "operator_type": "admin",
        "operator_name": "系统管理员",
        "remark": "同意使用",
        "created_at": "2026-12-15T06:10:00Z"
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## POST /api/v1/reservations/{reservation_id}/cancel

普通用户取消本人预约（`pending` 随时可取消，`approved` 须在 `start_time` 之前取消）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `user` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |
| reason | string \| null | body | ❌ | 取消原因，自动去首尾空白，最长 200 位（请求体可省略） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": null
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 409 | RESERVATION_EXPIRED |
| 409 | RESERVATION_STATUS_INVALID |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/reservations

管理端多条件分页查询全局预约记录，按创建时间与主键倒序排列。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| page | integer | query | ❌ | 页码，从 `1` 开始，默认 `1` |
| page_size | integer | query | ❌ | 每页条数，1~100，默认 `20` |
| status | string | query | ❌ | 状态筛选：`pending`（待审核）、`approved`（已通过）、`rejected`（已驳回）、`cancelled`（已取消） |
| lab_id | integer | query | ❌ | 实验室 ID 筛选（`>= 1`） |
| user_id | integer | query | ❌ | 预约用户 ID 筛选（`>= 1`） |
| keyword | string | query | ❌ | 搜索关键词，最长 64 位，模糊匹配实验室名称、预约人用户名/昵称与预约用途 |
| start_from | string | query | ❌ | 时间范围下界（带时区 ISO 8601，匹配 `end_time > start_from`） |
| end_to | string | query | ❌ | 时间范围上界（带时区 ISO 8601，匹配 `start_time < end_to`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "1",
        "lab_id": "1",
        "lab_name": "AI 综合实验室 A301",
        "lab_location": "实验楼 A 座 301",
        "start_time": "2026-12-20T02:00:00Z",
        "end_time": "2026-12-20T04:00:00Z",
        "attendee_count": 10,
        "purpose": "深度学习模型训练实验",
        "status": "pending",
        "created_at": "2026-12-15T06:00:00Z",
        "updated_at": "2026-12-15T06:00:00Z",
        "user_id": "2",
        "username": "zhangsan",
        "user_nickname": "张三"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/reservations/batch/approve

管理端批量审核通过预约（部分成功型，有效项提交生效，失败项汇总返回 `failed_items`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| ids | integer[] | body | ✅ | 预约 ID 列表（正整数，1~100 条，服务端自动去重） |
| remark | string \| null | body | ❌ | 审核备注，自动去首尾空白，最长 200 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "succeeded_count": 1,
    "failed_items": [
      {
        "id": "999",
        "code": "RESERVATION_NOT_FOUND",
        "message": "预约记录不存在"
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/reservations/batch/reject

管理端批量审核驳回预约（部分成功型，有效项提交生效，失败项汇总返回 `failed_items`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| ids | integer[] | body | ✅ | 预约 ID 列表（正整数，1~100 条，服务端自动去重） |
| remark | string | body | ✅ | 驳回原因，自动去首尾空白，1~200 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "succeeded_count": 1,
    "failed_items": [
      {
        "id": "2",
        "code": "RESERVATION_STATUS_INVALID",
        "message": "当前预约状态不允许执行此操作"
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/reservations/{reservation_id}

管理端查看单条预约详情，包含预约人联系方式与完整状态变更流水。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "lab_id": "1",
    "lab_name": "AI 综合实验室 A301",
    "lab_location": "实验楼 A 座 301",
    "start_time": "2026-12-20T02:00:00Z",
    "end_time": "2026-12-20T04:00:00Z",
    "attendee_count": 10,
    "purpose": "深度学习模型训练实验",
    "status": "pending",
    "created_at": "2026-12-15T06:00:00Z",
    "updated_at": "2026-12-15T06:00:00Z",
    "user_id": "2",
    "username": "zhangsan",
    "user_nickname": "张三",
    "user_phone": "13800138000",
    "user_email": "zhangsan@example.com",
    "logs": [
      {
        "id": "1",
        "action": "submit",
        "from_status": null,
        "to_status": "pending",
        "operator_id": "2",
        "operator_type": "user",
        "operator_name": "张三",
        "remark": null,
        "created_at": "2026-12-15T06:00:00Z"
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/reservations/{reservation_id}/approve

管理端审核通过单条待审核预约，复核未过开始时间、实验室开放状态、当前容量、当前开放时间与无时段冲突。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |
| remark | string \| null | body | ❌ | 审核备注，自动去首尾空白，最长 200 位（请求体可省略） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": null
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | EXCEEDS_LAB_CAPACITY |
| 400 | LAB_UNAVAILABLE |
| 400 | OUTSIDE_OPEN_HOURS |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 409 | RESERVATION_CONFLICT |
| 409 | RESERVATION_EXPIRED |
| 409 | RESERVATION_STATUS_INVALID |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/reservations/{reservation_id}/reject

管理端审核驳回单条待审核预约，需填写驳回原因。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |
| remark | string | body | ✅ | 驳回原因，自动去首尾空白，1~200 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": null
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 409 | RESERVATION_STATUS_INVALID |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/reservations/{reservation_id}/cancel

管理端干预取消未结束（`now < end_time`）的待审核或已通过预约，需填写取消原因。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| reservation_id | integer | path | ✅ | 预约主键 ID（`>= 1`） |
| reason | string | body | ✅ | 取消原因，自动去首尾空白，1~200 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": null
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | RESERVATION_NOT_FOUND |
| 409 | RESERVATION_EXPIRED |
| 409 | RESERVATION_STATUS_INVALID |
| 422 | VALIDATION_ERROR |
