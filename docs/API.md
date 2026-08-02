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

## POST `/api/images/generate`

根据提示词生成一张文旅宣传图片。支持竖版、方形和横版画幅：

```json
{
  "prompt": "清晨薄雾中的江南古镇，纪实旅行摄影，不添加文字或水印",
  "size": "1024x1536",
  "quality": "medium"
}
```

`size` 支持 `1024x1536`、`1024x1024`、`1536x1024`；`quality` 支持
`low`、`medium`、`high`。响应中的 `image_url` 可能是 base64 data URL 或图片地址。

默认 `IMAGE_PROVIDER=demo`，返回本地演示预览。在线生成可配置：

```dotenv
IMAGE_PROVIDER=openai
IMAGE_API_KEY=your-secret-key
IMAGE_BASE_URL=https://api.openai.com/v1
IMAGE_MODEL=gpt-image-2
```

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
