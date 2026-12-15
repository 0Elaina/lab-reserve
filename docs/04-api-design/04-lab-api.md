# 实验室模块 API

## GET /api/v1/lab-categories

公开获取全部实验室分类列表，按 `sort_order` 与主键升序排列。

**请求参数**

无请求参数

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": [
    {
      "id": "1",
      "name": "人工智能",
      "description": "GPU 算力与机器学习实验教学区",
      "sort_order": 0,
      "created_at": "2026-12-12T10:00:00Z",
      "updated_at": "2026-12-12T10:00:00Z"
    }
  ]
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 500 | INTERNAL_SERVER_ERROR |

## GET /api/v1/labs

公开分页查询实验室列表，自动过滤 `disabled` 状态实验室，按创建时间与主键倒序排列。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| page | integer | query | ❌ | 页码，从 `1` 开始，默认 `1` |
| page_size | integer | query | ❌ | 每页条数，1~100，默认 `20` |
| keyword | string | query | ❌ | 搜索关键词，最长 64 位，模糊匹配 `name`、`location`、`description` |
| category_id | integer | query | ❌ | 所属分类 ID（`>= 1`） |
| min_capacity | integer | query | ❌ | 最小容纳人数（`>= 1`） |
| status | string | query | ❌ | 状态筛选：`available`（开放可约）、`maintenance`（维护中）、`disabled`（自动过滤，传入将返回空列表） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "1",
        "category_id": "1",
        "category_name": "人工智能",
        "name": "AI 综合实验室 A301",
        "location": "实验楼 A 座 301",
        "capacity": 40,
        "cover_url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
        "status": "available",
        "created_at": "2026-12-12T10:05:00Z",
        "updated_at": "2026-12-12T10:05:00Z"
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
| 422 | VALIDATION_ERROR |

## GET /api/v1/labs/{lab_id}

公开获取单个实验室详情及周开放时间列表（`disabled` 状态实验室返回 `LAB_NOT_FOUND`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "category_id": "1",
    "category_name": "人工智能",
    "name": "AI 综合实验室 A301",
    "location": "实验楼 A 座 301",
    "capacity": 40,
    "cover_url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
    "status": "available",
    "created_at": "2026-12-12T10:05:00Z",
    "updated_at": "2026-12-12T10:05:00Z",
    "description": "配备 40 台 GPU 工作站，支持深度学习课程与科研实验",
    "open_hours": [
      {
        "day_of_week": 1,
        "open_time": "08:00:00",
        "close_time": "12:00:00"
      },
      {
        "day_of_week": 1,
        "open_time": "14:00:00",
        "close_time": "22:00:00"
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

## GET /api/v1/admin/lab-categories

管理端获取全部实验室分类列表，附带各分类下关联实验室数量 `lab_count`。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": [
    {
      "id": "1",
      "name": "人工智能",
      "description": "GPU 算力与机器学习实验教学区",
      "sort_order": 0,
      "created_at": "2026-12-12T10:00:00Z",
      "updated_at": "2026-12-12T10:00:00Z",
      "lab_count": 3
    }
  ]
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |

## POST /api/v1/admin/lab-categories

管理端新增实验室分类并返回新建主键 ID。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| name | string | body | ✅ | 分类名称，自动去首尾空白，1~32 位，全表唯一 |
| description | string \| null | body | ❌ | 分类说明，自动去首尾空白，最长 200 位 |
| sort_order | integer | body | ❌ | 排序权重，0~9999，默认 `0` |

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
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 409 | CATEGORY_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/admin/lab-categories/{category_id}

管理端全量更新指定实验室分类的名称、说明与排序权重。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| category_id | integer | path | ✅ | 分类主键 ID（`>= 1`） |
| name | string | body | ✅ | 分类名称，自动去首尾空白，1~32 位，全表唯一 |
| description | string \| null | body | ❌ | 分类说明，自动去首尾空白，最长 200 位，传 `null` 清空 |
| sort_order | integer | body | ❌ | 排序权重，0~9999，默认 `0` |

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
| 404 | CATEGORY_NOT_FOUND |
| 409 | CATEGORY_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## DELETE /api/v1/admin/lab-categories/{category_id}

管理端删除指定实验室分类，分类下存在关联实验室时拒绝删除。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| category_id | integer | path | ✅ | 分类主键 ID（`>= 1`） |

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
| 404 | CATEGORY_NOT_FOUND |
| 409 | CATEGORY_IN_USE |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/labs

管理端分页查询全状态实验室列表，按创建时间与主键倒序排列。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| page | integer | query | ❌ | 页码，从 `1` 开始，默认 `1` |
| page_size | integer | query | ❌ | 每页条数，1~100，默认 `20` |
| keyword | string | query | ❌ | 搜索关键词，最长 64 位，模糊匹配 `name`、`location`、`description` |
| category_id | integer | query | ❌ | 所属分类 ID（`>= 1`） |
| min_capacity | integer | query | ❌ | 最小容纳人数（`>= 1`） |
| status | string | query | ❌ | 状态筛选：`available`（开放可约）、`maintenance`（维护中）、`disabled`（已停用） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "1",
        "category_id": "1",
        "category_name": "人工智能",
        "name": "AI 综合实验室 A301",
        "location": "实验楼 A 座 301",
        "capacity": 40,
        "cover_url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
        "status": "available",
        "created_at": "2026-12-12T10:05:00Z",
        "updated_at": "2026-12-12T10:05:00Z"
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

## POST /api/v1/admin/labs

管理端新增实验室，校验所属分类与封面图片存在性，返回新建主键 ID。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| category_id | integer | body | ✅ | 所属分类 ID（`>= 1`） |
| name | string | body | ✅ | 实验室名称，自动去首尾空白，1~64 位，全表唯一 |
| location | string | body | ✅ | 实验室位置，自动去首尾空白，1~100 位 |
| capacity | integer | body | ✅ | 容纳人数，1~1000 |
| description | string \| null | body | ❌ | 实验室简介，自动去首尾空白，最长 2000 位 |
| cover_key | string \| null | body | ❌ | 封面图存储对象键（需位于 `image/` 目录且文件存在），1~255 位 |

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
| 400 | INVALID_COVER |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | CATEGORY_NOT_FOUND |
| 409 | LAB_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## PATCH /api/v1/admin/labs/batch/status

管理端批量修改实验室状态（全量事务，任一 ID 不存在时整批回滚并返回 `LAB_NOT_FOUND`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| ids | integer[] | body | ✅ | 实验室 ID 列表（正整数，1~100 条，服务端自动去重） |
| status | string | body | ✅ | 目标状态：`available`（开放可约）、`maintenance`（维护中）、`disabled`（已停用） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "affected_count": 2
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | LAB_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/labs/batch/delete

管理端批量删除实验室并级联清理其开放时间（全量事务，任一 ID 不存在或存在外键引用时整批回滚）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| ids | integer[] | body | ✅ | 实验室 ID 列表（正整数，1~100 条，服务端自动去重） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "affected_count": 2
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | LAB_NOT_FOUND |
| 409 | LAB_IN_USE |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/labs/{lab_id}

管理端获取实验室详情（包含全部状态、周开放时间及编辑表单回显所需的 `cover_key`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "category_id": "1",
    "category_name": "人工智能",
    "name": "AI 综合实验室 A301",
    "location": "实验楼 A 座 301",
    "capacity": 40,
    "cover_key": "image/2026/12/0193a7b2c3d470008000000000000001.png",
    "cover_url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
    "status": "available",
    "created_at": "2026-12-12T10:05:00Z",
    "updated_at": "2026-12-12T10:05:00Z",
    "description": "配备 40 台 GPU 工作站，支持深度学习课程与科研实验",
    "open_hours": [
      {
        "day_of_week": 1,
        "open_time": "08:00:00",
        "close_time": "12:00:00"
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
| 404 | LAB_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/admin/labs/{lab_id}

管理端全量更新指定实验室的基础信息与封面图对象键。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |
| category_id | integer | body | ✅ | 所属分类 ID（`>= 1`） |
| name | string | body | ✅ | 实验室名称，自动去首尾空白，1~64 位，全表唯一 |
| location | string | body | ✅ | 实验室位置，自动去首尾空白，1~100 位 |
| capacity | integer | body | ✅ | 容纳人数，1~1000 |
| description | string \| null | body | ❌ | 实验室简介，自动去首尾空白，最长 2000 位，传 `null` 清空 |
| cover_key | string \| null | body | ❌ | 封面图存储对象键（需位于 `image/` 目录且文件存在），1~255 位，传 `null` 清空 |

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
| 400 | INVALID_COVER |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | CATEGORY_NOT_FOUND |
| 404 | LAB_NOT_FOUND |
| 409 | LAB_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## PATCH /api/v1/admin/labs/{lab_id}/status

管理端修改单个实验室状态。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |
| status | string | body | ✅ | 目标状态：`available`（开放可约）、`maintenance`（维护中）、`disabled`（已停用） |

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
| 404 | LAB_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## DELETE /api/v1/admin/labs/{lab_id}

管理端删除单个未被引用的实验室，并级联清理其开放时间规则。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |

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
| 404 | LAB_NOT_FOUND |
| 409 | LAB_IN_USE |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/admin/labs/{lab_id}/open-hours

管理端全量替换指定实验室的周开放时间规则，校验整分钟精度、起止先后及同日时段不重叠（允许首尾相接）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| lab_id | integer | path | ✅ | 实验室主键 ID（`>= 1`） |
| items | object[] | body | ❌ | 开放时段列表，最多 70 条，默认 `[]`（传空数组清空开放时间）；每项包含 `day_of_week`（`1`=周一、`2`=周二、`3`=周三、`4`=周四、`5`=周五、`6`=周六、`7`=周日）、`open_time`（`HH:MM` 或 `HH:MM:00`，整分钟）、`close_time`（晚于 `open_time`，整分钟） |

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
| 400 | INVALID_OPEN_HOURS |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | LAB_NOT_FOUND |
| 422 | VALIDATION_ERROR |
