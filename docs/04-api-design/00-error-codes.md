# 全局错误码与响应规范

## 1. 统一响应信封

所有 REST 接口统一返回 `ApiResponse` 结构，业务成功统一返回 HTTP `200`：

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {}
}
```

业务异常或参数校验失败返回对应 HTTP 状态码，`data` 固定为 `null`。响应中的主键与资源 ID 统一序列化为字符串；单条修改/状态变更/删除类写接口遵循读写分离约定，成功时 `data` 固定为 `null`。

## 2. 通用错误码（`CommonApiCode`）

| HTTP 状态码 | 错误码 | 默认提示 |
| ----------- | ------ | -------- |
| 200 | SUCCESS | 响应成功 |
| 400 | BAD_REQUEST | 请求参数错误 |
| 401 | UNAUTHORIZED | 未登录或登录已过期 |
| 403 | FORBIDDEN | 无权限访问 |
| 403 | ACCOUNT_DISABLED | 账号已被禁用 |
| 404 | NOT_FOUND | 请求的资源不存在 |
| 405 | METHOD_NOT_ALLOWED | 请求方法不允许 |
| 409 | CONFLICT | 数据冲突 |
| 422 | VALIDATION_ERROR | 参数校验失败 |
| 429 | TOO_MANY_REQUESTS | 请求过于频繁, 请稍后再试 |
| 500 | DATABASE_ERROR | 数据库操作异常 |
| 500 | INTERNAL_SERVER_ERROR | 服务器内部错误 |
| 503 | SERVICE_UNAVAILABLE | 服务暂不可用 |

## 3. 认证模块错误码（`AuthApiCode`）

| HTTP 状态码 | 错误码 | 默认提示 |
| ----------- | ------ | -------- |
| 400 | INVALID_OLD_PASSWORD | 原密码错误 |
| 400 | PASSWORD_UNCHANGED | 新密码不能与原密码相同 |
| 401 | INVALID_CREDENTIALS | 用户名或密码错误 |
| 403 | PORTAL_ACCESS_DENIED | 当前账号无权登录该入口 |
| 409 | USERNAME_ALREADY_EXISTS | 用户名已存在 |

## 4. 用户模块错误码（`UserApiCode`）

| HTTP 状态码 | 错误码 | 默认提示 |
| ----------- | ------ | -------- |
| 400 | INVALID_AVATAR | 无效的头像文件 |
| 404 | USER_NOT_FOUND | 用户不存在 |

## 5. 实验室模块错误码（`LabApiCode`）

| HTTP 状态码 | 错误码 | 默认提示 |
| ----------- | ------ | -------- |
| 400 | INVALID_COVER | 无效的封面图片 |
| 400 | INVALID_OPEN_HOURS | 开放时间段存在重叠或格式错误 |
| 404 | CATEGORY_NOT_FOUND | 实验室分类不存在 |
| 404 | LAB_NOT_FOUND | 实验室不存在 |
| 409 | CATEGORY_ALREADY_EXISTS | 实验室分类名称已存在 |
| 409 | CATEGORY_IN_USE | 该分类下存在实验室, 无法删除 |
| 409 | LAB_ALREADY_EXISTS | 实验室名称已存在 |
| 409 | LAB_IN_USE | 该实验室存在关联记录, 无法删除 |

## 6. 预约模块错误码（`ReservationApiCode`）

| HTTP 状态码 | 错误码 | 默认提示 |
| ----------- | ------ | -------- |
| 400 | EXCEEDS_LAB_CAPACITY | 预约人数超出实验室最大容纳人数 |
| 400 | INVALID_RESERVATION_TIME | 预约时间不符合规则 |
| 400 | LAB_UNAVAILABLE | 实验室当前不可预约 |
| 400 | OUTSIDE_OPEN_HOURS | 预约时段不在实验室开放时间内 |
| 400 | RESERVATION_LIMIT_EXCEEDED | 当前有效预约数量已达上限 |
| 404 | RESERVATION_NOT_FOUND | 预约记录不存在 |
| 409 | RESERVATION_CONFLICT | 所选时段与已有预约冲突 |
| 409 | RESERVATION_EXPIRED | 预约已过允许操作时间 |
| 409 | RESERVATION_STATUS_INVALID | 当前预约状态不允许执行此操作 |
