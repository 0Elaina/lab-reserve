# 认证模块 API

## POST /api/v1/auth/register

普通用户自助注册并即时激活，注册成功后自动创建会话并返回双令牌与账号摘要。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| username | string | body | ✅ | 用户名，3~32 位，仅允许英文字母、数字、`_`、`.`、`-` |
| password | string | body | ✅ | 密码，8~64 位，仅允许可打印 ASCII 字符（`[\x21-\x7e]`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 1800,
    "account": {
      "id": "1",
      "username": "alice",
      "nickname": "alice",
      "avatar_url": null,
      "account_type": "user",
      "role": "user"
    }
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 409 | USERNAME_ALREADY_EXISTS |
| 422 | VALIDATION_ERROR |

## POST /api/v1/auth/login

用户端登录，仅允许启用状态的 `user` 大类账号登录并签发双令牌。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| username | string | body | ✅ | 登录用户名（自动去除首尾空白，1~64 位） |
| password | string | body | ✅ | 登录密码（1~64 位） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 1800,
    "account": {
      "id": "1",
      "username": "alice",
      "nickname": "alice",
      "avatar_url": null,
      "account_type": "user",
      "role": "user"
    }
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | INVALID_CREDENTIALS |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/auth/refresh

用户端刷新令牌，校验 `user` 账号会话有效性并轮转返回新双令牌。
同一旧令牌并发条件更新落败时返回 401 且保留胜出会话；若轮转提交后再提交旧令牌，则按重放检测自动吊销整条会话并返回 401。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| refresh_token | string | body | ✅ | 当前有效的用户端 Refresh Token（自动去除首尾空白） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 1800,
    "account": {
      "id": "1",
      "username": "alice",
      "nickname": "alice",
      "avatar_url": null,
      "account_type": "user",
      "role": "user"
    }
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/auth/logout

用户端退出登录，吊销当前 Refresh Token 对应的 `user` 认证会话（重复登出幂等成功）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| refresh_token | string | body | ✅ | 待吊销的用户端 Refresh Token（自动去除首尾空白） |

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
| 403 | PORTAL_ACCESS_DENIED |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/auth/password

用户端修改当前登录 `user` 账号密码，成功后原子吊销该账号全部活跃认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| old_password | string | body | ✅ | 原密码，1~64 位 |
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
| 400 | INVALID_OLD_PASSWORD |
| 400 | PASSWORD_UNCHANGED |
| 401 | UNAUTHORIZED |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/auth/login

管理端登录，仅允许启用状态的 `admin` 大类账号登录并签发双令牌。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| username | string | body | ✅ | 管理员用户名（自动去除首尾空白，1~64 位） |
| password | string | body | ✅ | 管理员密码（1~64 位） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 1800,
    "account": {
      "id": "1",
      "username": "admin",
      "nickname": "admin",
      "avatar_url": null,
      "account_type": "admin",
      "role": "admin"
    }
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | INVALID_CREDENTIALS |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/auth/refresh

管理端刷新令牌，校验 `admin` 账号会话有效性并轮转返回新双令牌。
同一旧令牌并发条件更新落败时返回 401 且保留胜出会话；若轮转提交后再提交旧令牌，则按重放检测自动吊销整条会话并返回 401。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| refresh_token | string | body | ✅ | 当前有效的管理端 Refresh Token（自动去除首尾空白） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 1800,
    "account": {
      "id": "1",
      "username": "admin",
      "nickname": "admin",
      "avatar_url": null,
      "account_type": "admin",
      "role": "admin"
    }
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 401 | UNAUTHORIZED |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |

## POST /api/v1/admin/auth/logout

管理端退出登录，吊销当前 Refresh Token 对应的 `admin` 认证会话（重复登出幂等成功）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| refresh_token | string | body | ✅ | 待吊销的管理端 Refresh Token（自动去除首尾空白） |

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
| 403 | PORTAL_ACCESS_DENIED |
| 422 | VALIDATION_ERROR |

## PUT /api/v1/admin/auth/password

管理端修改当前登录 `admin` 账号密码，成功后原子吊销该账号全部活跃认证会话。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>`（需 `admin` 账号大类） |
| old_password | string | body | ✅ | 原密码，1~64 位 |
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
| 400 | INVALID_OLD_PASSWORD |
| 400 | PASSWORD_UNCHANGED |
| 401 | UNAUTHORIZED |
| 403 | FORBIDDEN |
| 403 | PORTAL_ACCESS_DENIED |
| 403 | ACCOUNT_DISABLED |
| 422 | VALIDATION_ERROR |
