# 全局错误码表

所有接口统一返回 `{ "code": "...", "message": "...", "data": null }` 并配合对应 HTTP 状态码。

## 通用框架错误码

| HTTP 状态码 | 错误码 | 说明 |
| --- | --- | --- |
| 400 | BAD_REQUEST | 请求参数错误 |
| 401 | UNAUTHORIZED | 未登录或访问令牌无效 |
| 403 | FORBIDDEN | 无权限执行该操作 |
| 404 | NOT_FOUND | 请求的资源不存在 |
| 405 | METHOD_NOT_ALLOWED | 请求方法不允许 |
| 409 | CONFLICT | 资源状态冲突 |
| 422 | VALIDATION_ERROR | 请求参数校验失败 |
| 500 | INTERNAL_SERVER_ERROR | 服务器内部错误 |

## 文件存储错误码

| HTTP 状态码 | 错误码 | 说明 |
| --- | --- | --- |
| 400 | INVALID_FILE_PATH | 文件路径无效或非法 |
| 400 | INVALID_FILE_SUBDIR | 存储子目录名称不合法 |
| 400 | INVALID_FILE_TYPE | 不支持的文件类型或格式不匹配 |
| 400 | EMPTY_FILE | 上传文件不能为空 |
| 413 | FILE_TOO_LARGE | 上传文件大小超出限制 |

## 用户与认证模块错误码

| HTTP 状态码 | 错误码 | 说明 |
| --- | --- | --- |
| 400 | INVALID_OLD_PASSWORD | 原密码错误 |
| 400 | INVALID_ACCOUNT_ROLE | 账号类型与角色不匹配 |
| 400 | CANNOT_MODIFY_SELF_STATUS | 不能禁用当前登录账号 |
| 401 | INVALID_CREDENTIALS | 用户名或密码错误 |
| 401 | INVALID_REFRESH_TOKEN | 刷新令牌或认证会话无效 |
| 403 | ACCOUNT_DISABLED | 账号已被禁用 |
| 404 | ACCOUNT_NOT_FOUND | 账号不存在 |
| 409 | USERNAME_ALREADY_EXISTS | 用户名已存在 |
