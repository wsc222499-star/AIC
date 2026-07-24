# API 使用说明

启动后访问：

- Swagger：`http://127.0.0.1:8000/docs`
- ReDoc：`http://127.0.0.1:8000/redoc`

## POST `/api/convert`

```json
{
  "source_text": "至少 30 字的已脱敏官方讲解词",
  "platform": "all",
  "audience": "年轻游客",
  "goal": "收藏种草",
  "tone": "自然松弛",
  "video_duration": "15s"
}
```

`platform` 支持 `all`、`xiaohongshu`、`video`、`moments`。

响应包含：

- `outputs`：平台内容；
- `facts`：原文事实及字符位置；
- `validation`：准确率、可疑事实与发布门槛；
- `provider` / `model`：实际使用的生成引擎；
- `cached`：是否命中相同输入缓存。

## POST `/api/convert/stream`

请求体与 `/api/convert` 相同，响应类型为 `text/event-stream`：

- `progress`：处理阶段；
- `platform`：开始输出的平台；
- `chunk`：文本分片；
- `complete`：完整结构化结果；
- `error`：流内错误。

## GET `/api/history`

参数：`page`、`page_size`、`platform`。

## POST `/api/feedback`

```json
{
  "conversion_id": "转换记录 UUID",
  "platform": "xiaohongshu",
  "rating": 5,
  "comment": "建议"
}
```

## 其他接口

- `GET /api/health`
- `GET /api/metrics`

