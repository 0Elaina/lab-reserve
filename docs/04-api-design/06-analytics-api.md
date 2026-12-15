# 数据统计模块 API

## GET /api/v1/admin/analytics/overview

管理端获取实验室/用户/待审核实时快照与时间窗预约概览（利用率分母按当前周开放规则自 `max(start_date, 实验室创建日)` 估算）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| start_date | string | query | ❌ | 统计起始业务自然日（`YYYY-MM-DD`，未传且 `end_date` 未传时默认最近 30 天含今日，最大跨度 366 天） |
| end_date | string | query | ❌ | 统计结束业务自然日（`YYYY-MM-DD`，须不早于 `start_date`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "start_date": "2026-11-16",
    "end_date": "2026-12-15",
    "total_labs": 12,
    "available_labs": 10,
    "maintenance_labs": 1,
    "disabled_labs": 1,
    "total_users": 86,
    "pending_reservations": 4,
    "period_reservations": 120,
    "period_approved_reservations": 92,
    "approval_rate": 0.8519,
    "approved_hours": 184.5,
    "utilization_rate": 0.4235
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | BAD_REQUEST |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/analytics/trends

管理端按日/周/月获取自动连续补零的预约趋势序列，以及时间窗内全部 4 个预约状态的分布与占比。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| start_date | string | query | ❌ | 统计起始业务自然日（`YYYY-MM-DD`，默认最近 30 天含今日，最大跨度 366 天） |
| end_date | string | query | ❌ | 统计结束业务自然日（`YYYY-MM-DD`） |
| granularity | string | query | ❌ | 时间粒度：`day`（按日，默认）、`week`（ISO 自然周，格式 `YYYY-Www`）、`month`（自然月，格式 `YYYY-MM`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "start_date": "2026-12-14",
    "end_date": "2026-12-15",
    "granularity": "day",
    "series": [
      {
        "period": "2026-12-14",
        "total": 5,
        "pending": 1,
        "approved": 3,
        "rejected": 1,
        "cancelled": 0
      },
      {
        "period": "2026-12-15",
        "total": 0,
        "pending": 0,
        "approved": 0,
        "rejected": 0,
        "cancelled": 0
      }
    ],
    "status_distribution": [
      {
        "status": "pending",
        "count": 1,
        "ratio": 0.2
      },
      {
        "status": "approved",
        "count": 3,
        "ratio": 0.6
      },
      {
        "status": "rejected",
        "count": 1,
        "ratio": 0.2
      },
      {
        "status": "cancelled",
        "count": 0,
        "ratio": 0.0
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | BAD_REQUEST |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/analytics/lab-ranking

管理端获取实验室热度排行，申请次数统计全部状态，累计时长与单室利用率仅统计 `approved`（开放时长按当前周规则自 `max(start_date, 创建日)` 估算）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| start_date | string | query | ❌ | 统计起始业务自然日（`YYYY-MM-DD`，默认最近 30 天含今日，最大跨度 366 天） |
| end_date | string | query | ❌ | 统计结束业务自然日（`YYYY-MM-DD`） |
| sort_by | string | query | ❌ | 排序字段：`reservation_count`（总申请次数，默认）、`approved_hours`（已通过累计小时数）、`utilization_rate`（单室利用率） |
| limit | integer | query | ❌ | 返回条数上限，1~50，默认 `10` |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "start_date": "2026-11-16",
    "end_date": "2026-12-15",
    "sort_by": "reservation_count",
    "items": [
      {
        "lab_id": "1",
        "lab_name": "AI 综合实验室 A301",
        "category_name": "人工智能",
        "reservation_count": 32,
        "approved_count": 26,
        "approved_hours": 54.0,
        "utilization_rate": 0.45
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | BAD_REQUEST |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/analytics/category-distribution

管理端获取全部实验室分类（含 0 预约分类）的预约次数、已通过时长及各自占比分布。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| start_date | string | query | ❌ | 统计起始业务自然日（`YYYY-MM-DD`，默认最近 30 天含今日，最大跨度 366 天） |
| end_date | string | query | ❌ | 统计结束业务自然日（`YYYY-MM-DD`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "start_date": "2026-11-16",
    "end_date": "2026-12-15",
    "items": [
      {
        "category_id": "1",
        "category_name": "人工智能",
        "lab_count": 3,
        "reservation_count": 60,
        "approved_count": 48,
        "approved_hours": 96.0,
        "reservation_ratio": 0.5,
        "hours_ratio": 0.5203
      }
    ]
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | BAD_REQUEST |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |
