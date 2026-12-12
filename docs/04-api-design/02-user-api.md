# 用户模块 API

## GET /api/v1/users/me

获取当前登录账号的个人完整资料（C 端与 B 端共用）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "username": "alice",
    "nickname": "Alice",
    "avatar_url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
    "email": "alice@example.com",
    "phone": "13800138000",
    "account_type": "user",
    "role": "user",
    "status": "active",
    "last_login_at": "2026-12-11T08:00:00Z",
    "created_at": "2026-12-11T07:30:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |

## PUT /api/v1/users/me

全量更新当前登录账号的基础文本资料（C 端与 B 端共用）；`nickname` 为 `null` 时回落为 `username`。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| nickname | string \| null | body | ❌ | 昵称，自动去首尾空白，1~32 位；传 `null` 时回落为 `username` |
| email | string \| null | body | ❌ | 联系邮箱，自动去首尾空白，最长 255 位，传 `null` 清空 |
| phone | string \| null | body | ❌ | 联系电话，自动去首尾空白，匹配 `^[0-9+\-]{5,20}$`，传 `null` 清空 |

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
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/users/me/avatar

更新或清空当前登录账号的头像（C 端与 B 端共用），需先通过文件上传接口上传 `image` 类别文件。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| avatar_key | string \| null | body | ❌ | 图片存储对象键（需以 `image/` 开头且文件存在），1~255 位；传 `null` 清空头像 |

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
| 400 | INVALID_AVATAR |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/users

管理端分页查询普通用户列表（固定仅返回 `account_type=user` 账号），按创建时间与主键倒序排列。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| page | integer | query | ❌ | 页码，从 `1` 开始，默认 `1` |
| page_size | integer | query | ❌ | 每页条数，1~100，默认 `20` |
| keyword | string | query | ❌ | 关键词，最长 64 位，模糊匹配 `username`、`nickname`、`email`、`phone` |
| status | string | query | ❌ | 账号状态筛选：`active`（启用）、`disabled`（禁用） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "2",
        "username": "alice",
        "nickname": "Alice",
        "avatar_url": null,
        "email": "alice@example.com",
        "phone": "13800138000",
        "account_type": "user",
        "role": "user",
        "status": "active",
        "last_login_at": "2026-12-11T08:00:00Z",
        "created_at": "2026-12-11T07:30:00Z"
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

## GET /api/v1/admin/users/{user_id}

管理端查看单个普通用户详情（目标不存在或为管理员账号时统一返回 `USER_NOT_FOUND`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| user_id | integer | path | ✅ | 普通用户主键 ID（`>= 1`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "2",
    "username": "alice",
    "nickname": "Alice",
    "avatar_url": null,
    "email": "alice@example.com",
    "phone": "13800138000",
    "account_type": "user",
    "role": "user",
    "status": "active",
    "last_login_at": "2026-12-11T08:00:00Z",
    "created_at": "2026-12-11T07:30:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | USER_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PATCH /api/v1/admin/users/{user_id}/status

管理端启用或禁用指定普通用户；设为 `disabled` 时同事务吊销该用户全部活跃认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| user_id | integer | path | ✅ | 普通用户主键 ID（`>= 1`） |
| status | string | body | ✅ | 目标状态：`active`（启用）、`disabled`（禁用） |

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
| 404 | USER_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/admin/users/{user_id}/password

管理端重置指定普通用户的登录密码，并在同一事务中吊销其全部活跃认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| user_id | integer | path | ✅ | 普通用户主键 ID（`>= 1`） |
| new_password | string | body | ✅ | 新密码，8~64 位，仅允许可打印 ASCII 字符（`[\x21-\x7e]`） |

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
| 404 | USER_NOT_FOUND |
| 422 | VALIDATION_ERROR |
