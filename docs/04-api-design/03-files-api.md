# 文件模块 API

## POST /api/v1/files/upload

上传通用文件到本地静态存储目录，按文件大类执行扩展名、统一大小上限与真实文件内容校验（`multipart/form-data`）。

**请求参数**

| 字段 | 类型 | 位置(body/query/path/header) | 必填 | 说明（枚举须写全映射） |
| ---- | ---- | ---------------------------- | ---- | ---------------------- |
| Authorization | string | header | ✅ | `Bearer <access_token>` |
| file | file | body | ✅ | 待上传文件，大小不超过 `STORAGE_MAX_FILE_SIZE_MB`（默认 10 MB） |
| category | string | body | ✅ | 文件大类：`image`（`jpg`/`jpeg`/`png`/`webp`/`gif`）、`document`（`pdf`/`doc`/`docx`/`xls`/`xlsx`/`ppt`/`pptx`/`txt`/`md`/`csv`） |

**响应示例**

```json
{
  "code": "SUCCESS",
  "message": "响应成功",
  "data": {
    "object_key": "image/2026/12/0193a7b2c3d470008000000000000001.png",
    "url": "/uploads/image/2026/12/0193a7b2c3d470008000000000000001.png",
    "original_filename": "avatar.png",
    "content_type": "image/png",
    "size": 24576
  }
}
```

**错误码**

| 状态码 | 错误码 |
| ------ | ------ |
| 400 | BAD_REQUEST |
| 401 | UNAUTHORIZED |
| 422 | VALIDATION_ERROR |
