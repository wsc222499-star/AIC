# 四人团队 6 小时任务拆解

## 后端工程师 A：AI 核心引擎

交付位置：

- `backend/app/services/prompt_service.py`
- `backend/app/services/ai_service.py`
- `backend/app/services/fact_service.py`

任务：

1. 小红书、短视频、朋友圈三套独立 Prompt；
2. OpenAI 兼容接口封装，支持 OpenAI、通义千问、文心一言兼容端点和自定义网关；
3. 上游流式 token 解析、超时与指数退避重试；
4. 地点、年代、人物、票价、数字、典故等事实抽取；
5. 新增事实、关系冲突和主体改绑检查。

## 后端工程师 B：API 与业务逻辑

交付位置：

- `backend/app/api/routes.py`
- `backend/app/services/conversion_service.py`
- `backend/app/models/conversion.py`
- `backend/app/schemas/conversion.py`

任务：

1. FastAPI 与 CORS、环境变量；
2. `POST /api/convert`、`POST /api/convert/stream`；
3. `GET /api/history`、`POST /api/feedback`；
4. SQLAlchemy 2.0 + SQLite 转换记录和反馈模型；
5. 缓存命中时避免重复调用模型。

## 后端工程师 C：工程化与部署

交付位置：

- `backend/Dockerfile`
- `frontend/Dockerfile`
- `docker-compose.yml`
- `backend/tests/`
- `postman/`
- `backend/app/core/observability.py`

任务：

1. 双容器构建，SQLite 使用持久化数据卷；
2. Swagger/OpenAPI、Postman 测试集和 pytest；
3. 滑动窗口限流、TTL 缓存、结构化请求日志；
4. `/api/metrics` 基础监控指标；
5. 健康检查和非 root 后端容器。

## 前端工程师：Vue 用户界面

交付位置：

- `frontend/src/App.vue`
- `frontend/src/components/`
- `frontend/src/api/client.js`
- `frontend/src/styles/index.css`

任务：

1. Vue 3 + Vite + Element Plus；
2. 输入、平台/受众/语气参数、15 秒/60 秒脚本；
3. SSE 打字机输出、一键复制、Markdown 导出；
4. 事实高亮、可疑事实警告；
5. 历史记录抽屉和结果反馈；
6. 桌面与移动端响应式设计。

## 并行协作节奏

| 时间 | 后端 A | 后端 B | 后端 C | 前端 |
|---|---|---|---|---|
| 0–2h | Prompt、AI 封装 | 框架、模型、Schema | Docker、测试框架 | 脚手架、主界面 |
| 2–4h | 事实校验 | API、数据库 | 测试、缓存、限流 | SSE、结果区、历史 |
| 4–6h | 边界案例、联调 | 联调、修复 | 构建、验收 | 响应式、联调 |

