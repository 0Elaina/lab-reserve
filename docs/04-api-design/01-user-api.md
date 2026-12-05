# 用户认证与账号管理接口

## POST /api/v1/auth/register

注册普通用户账号并自动签发访问令牌，同时通过 HttpOnly Cookie 下发刷新令牌。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| username | string | body | ✅ | 用户名，3~32 位，仅允许英文字母、数字及 `_.-` |
| password | string | body | ✅ | 密码，8~64 位，仅允许可见 ASCII 非空白字符 |
| nickname | string | body | ❌ | 显示昵称，最大 64 位，不传或空白默认取用户名 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 1800
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 409 | USERNAME_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## POST /api/v1/auth/login

校验用户端账号的用户名与密码，返回访问令牌并通过 HttpOnly Cookie（`refresh_token`，路径 `/api/v1/auth`）下发刷新令牌。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| username | string | body | ✅ | 用户名（非空） |
| password | string | body | ✅ | 密码（非空） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 1800
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | INVALID_CREDENTIALS |
| 403 | FORBIDDEN |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/auth/refresh

读取 HttpOnly Cookie 中的刷新令牌，校验有效会话后换发新的访问令牌。

**请求参数**

无请求参数（浏览器自动携带 `refresh_token` HttpOnly Cookie）。

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 1800
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | INVALID_REFRESH_TOKEN |
| 403 | ACCOUNT_DISABLED |

## POST /api/v1/auth/logout

撤销当前刷新令牌对应的认证会话并清除浏览器刷新令牌 Cookie。

**请求参数**

无请求参数（浏览器自动携带 `refresh_token` HttpOnly Cookie）。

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
| --- | --- |
| 500 | INTERNAL_SERVER_ERROR |

## POST /api/v1/admin/auth/login

校验管理端账号的用户名与密码，返回访问令牌并通过管理端独立 HttpOnly Cookie（`admin_refresh_token`，路径 `/api/v1/admin/auth`）下发刷新令牌。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| username | string | body | ✅ | 管理员用户名（非空） |
| password | string | body | ✅ | 密码（非空） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 1800
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | INVALID_CREDENTIALS |
| 403 | FORBIDDEN |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/auth/refresh

读取管理端 HttpOnly Cookie 中的刷新令牌，校验有效会话与管理端归属后换发新的访问令牌。

**请求参数**

无请求参数（浏览器自动携带 `admin_refresh_token` HttpOnly Cookie）。

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "expires_in": 1800
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | INVALID_REFRESH_TOKEN |
| 403 | ACCOUNT_DISABLED |

## POST /api/v1/admin/auth/logout

撤销当前管理端认证会话并清除浏览器管理端刷新令牌 Cookie。

**请求参数**

无请求参数（浏览器自动携带 `admin_refresh_token` HttpOnly Cookie）。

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
| --- | --- |
| 500 | INTERNAL_SERVER_ERROR |

## GET /api/v1/accounts/me

获取当前登录账号的完整资料信息。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "username": "alice_01",
    "nickname": "Alice",
    "avatar": "/uploads/avatars/2026/12/01a24519-0a60-7082-9053-4969519e4a21.jpg",
    "email": "alice@lab.edu",
    "phone": "13800001111",
    "account_type": "user",
    "role": "user",
    "status": "active",
    "created_at": "2026-12-05T07:30:00Z",
    "updated_at": "2026-12-05T07:35:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 404 | ACCOUNT_NOT_FOUND |

## PATCH /api/v1/accounts/me

局部更新当前登录账号的昵称、邮箱与手机号。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| nickname | string | body | ❌ | 显示昵称，1~64 位非空字符串 |
| email | string | body | ❌ | 联系邮箱，传空串表示清空 |
| phone | string | body | ❌ | 联系电话，最大 20 位，传空串表示清空 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "username": "alice_01",
    "nickname": "Alice",
    "avatar": null,
    "email": "alice@lab.edu",
    "phone": null,
    "account_type": "user",
    "role": "user",
    "status": "active",
    "created_at": "2026-12-05T07:30:00Z",
    "updated_at": "2026-12-05T07:36:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 404 | ACCOUNT_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/accounts/me/avatar

上传并更换当前账号头像（仅允许图片类型），更新成功后自动清理旧头像文件。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| file | file | body | ✅ | 表单文件字段 `multipart/form-data`，支持 jpg/jpeg/png/webp |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "1",
    "username": "alice_01",
    "nickname": "Alice",
    "avatar": "/uploads/avatars/2026/12/01a24519-0a60-7082-9053-4969519e4a21.jpg",
    "email": null,
    "phone": null,
    "account_type": "user",
    "role": "user",
    "status": "active",
    "created_at": "2026-12-05T07:30:00Z",
    "updated_at": "2026-12-05T07:40:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 400 | INVALID_FILE_TYPE |
| 400 | EMPTY_FILE |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 404 | ACCOUNT_NOT_FOUND |
| 413 | FILE_TOO_LARGE |

## PUT /api/v1/accounts/me/password

校验原密码并修改当前账号密码，成功后吊销该账号全部认证会话并清除刷新 Cookie。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| old_password | string | body | ✅ | 原密码（非空） |
| new_password | string | body | ✅ | 新密码，8~64 位可见 ASCII 非空白字符 |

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
| --- | --- |
| 400 | INVALID_OLD_PASSWORD |
| 401 | UNAUTHORIZED |
| 403 | ACCOUNT_DISABLED |
| 404 | ACCOUNT_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/accounts

管理员按关键词、账号类型与状态条件分页查询账号列表。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | 管理端账号的 `Bearer <access_token>` |
| page | int | query | ❌ | 页码，默认 1，最小值 1 |
| page_size | int | query | ❌ | 每页条数，默认 20，范围 1~100 |
| keyword | string | query | ❌ | 用户名或昵称模糊匹配关键词（自动转义通配符） |
| account_type | string | query | ❌ | 账号类型：`user`=用户端账号，`admin`=管理端账号 |
| status | string | query | ❌ | 账号状态：`active`=正常，`disabled`=禁用 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "items": [
      {
        "id": "1",
        "username": "admin",
        "nickname": "admin",
        "avatar": null,
        "email": null,
        "phone": null,
        "account_type": "admin",
        "role": "admin",
        "status": "active",
        "created_at": "2026-12-05T07:30:00Z",
        "updated_at": "2026-12-05T07:30:00Z"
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
| --- | --- |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/accounts

管理员在后台创建新账号，校验账号类型与角色归属关系。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | 管理端账号的 `Bearer <access_token>` |
| username | string | body | ✅ | 用户名，3~32 位，仅允许英文字母、数字及 `_.-` |
| password | string | body | ✅ | 密码，8~64 位可见 ASCII 非空白字符 |
| nickname | string | body | ❌ | 显示昵称，不传默认取用户名 |
| account_type | string | body | ❌ | 账号类型：`user`=用户端账号（默认），`admin`=管理端账号 |
| role | string | body | ❌ | 账号角色：`user`=普通用户（默认），`admin`=管理员（须与 `account_type` 匹配） |
| email | string | body | ❌ | 联系邮箱 |
| phone | string | body | ❌ | 联系电话，最大 20 位 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "2",
    "username": "admin_02",
    "nickname": "admin_02",
    "avatar": null,
    "email": null,
    "phone": null,
    "account_type": "admin",
    "role": "admin",
    "status": "active",
    "created_at": "2026-12-05T08:00:00Z",
    "updated_at": "2026-12-05T08:00:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 400 | INVALID_ACCOUNT_ROLE |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 409 | USERNAME_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## GET /api/v1/admin/accounts/{account_id}

管理员查询指定 ID 的账号详情。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | 管理端账号的 `Bearer <access_token>` |
| account_id | int | path | ✅ | 账号 ID，正整数 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "2",
    "username": "alice_01",
    "nickname": "Alice",
    "avatar": null,
    "email": null,
    "phone": null,
    "account_type": "user",
    "role": "user",
    "status": "active",
    "created_at": "2026-12-05T08:00:00Z",
    "updated_at": "2026-12-05T08:00:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | ACCOUNT_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PATCH /api/v1/admin/accounts/{account_id}/status

管理员启用或禁用单个账号，禁用时同步吊销该账号全部认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | 管理端账号的 `Bearer <access_token>` |
| account_id | int | path | ✅ | 账号 ID，正整数 |
| status | string | body | ✅ | 目标状态：`active`=正常，`disabled`=禁用 |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "id": "2",
    "username": "alice_01",
    "nickname": "Alice",
    "avatar": null,
    "email": null,
    "phone": null,
    "account_type": "user",
    "role": "user",
    "status": "disabled",
    "created_at": "2026-12-05T08:00:00Z",
    "updated_at": "2026-12-05T08:05:00Z"
  }
}
```

**错误码**

| 状态码 | 错误码 |
| --- | --- |
| 400 | CANNOT_MODIFY_SELF_STATUS |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 404 | ACCOUNT_NOT_FOUND |
| 422 | VALIDATION_ERROR |

## PATCH /api/v1/admin/accounts/batch/status

管理员通过单条集合 SQL 批量启用或禁用多个账号，禁用时同步批量吊销其认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| --- | --- | --- | --- | --- |
| Authorization | string | header | ✅ | 管理端账号的 `Bearer <access_token>` |
| account_ids | int[] | body | ✅ | 账号 ID 列表（1~100 个正整数，自动去重） |
| status | string | body | ✅ | 目标状态：`active`=正常，`disabled`=禁用 |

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
| --- | --- |
| 400 | CANNOT_MODIFY_SELF_STATUS |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 422 | VALIDATION_ERROR |
