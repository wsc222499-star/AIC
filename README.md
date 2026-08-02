# 旅语 AI · 文旅内容转换平台

面向景区新媒体运营、市场推广人员和文旅 MCN 团队的全栈 Web 应用。输入一份经过审核和脱敏的景区官方讲解词，一键生成：

- 小红书种草文：姐妹感、emoji、钩子、标签、封面建议；
- 短视频脚本：15 秒/60 秒版本、黄金开场、口播、分镜和节奏；
- 朋友圈/海报：精炼文案、海报金句、九宫格拍摄建议。
- 文旅宣传图：根据讲解词或自定义提示词生成竖版、方形或横版图片。

系统会在模型调用前锁定地点、年代、人物、数字、票价和典故，生成后再次执行独立事实校验。发现新增硬事实、关系冲突或主体改绑时，结果会被标记为不可发布。

## 技术栈

- 后端：Python 3.11、FastAPI、SQLAlchemy 2、SQLite、httpx；
- 前端：Vue 3、Vite、Element Plus、Axios；
- 流式交互：Server-Sent Events；
- 部署：Docker Compose、Nginx；
- 测试：pytest、FastAPI TestClient、Vite production build。

## 最快启动：Docker

要求安装 Docker Desktop。

```bash
cp .env.example .env
docker compose up --build
```

打开：

- Web 页面：<http://127.0.0.1:5173>
- Swagger：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

默认 `AI_PROVIDER=demo`，不需要 API Key 即可完整演示。

## 本地开发

要求 Python 3.11+、Node.js 20.12+。

后端：

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

前端：

```bash
cd frontend
npm install
npm run dev
```

## 配置在线模型

在项目根目录创建 `.env`，至少配置：

```dotenv
AI_PROVIDER=openai
AI_API_KEY=your-secret-key
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=your-model

IMAGE_PROVIDER=openai
IMAGE_API_KEY=your-secret-key
IMAGE_BASE_URL=https://api.openai.com/v1
IMAGE_MODEL=gpt-image-2
```

`AI_PROVIDER` 支持 `openai`、`qwen`、`wenxin`、`custom`。这些模式统一调用 OpenAI 兼容的 Chat Completions 接口；使用国产模型时，将 `AI_BASE_URL`、`AI_CHAT_PATH` 和 `AI_MODEL` 改为服务商提供的兼容端点及模型名称。

API Key 只由 FastAPI 后端读取，不会进入 Vue 构建产物或浏览器响应。在线模型失败时默认降级到本地演示引擎，可通过 `AI_ALLOW_DEMO_FALLBACK=false` 关闭降级。

## 主要 API

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/api/convert` | 非流式生成平台内容 |
| POST | `/api/convert/stream` | SSE 流式生成 |
| POST | `/api/images/generate` | 生成文旅宣传图片 |
| GET | `/api/history` | 查询 SQLite 历史记录 |
| POST | `/api/feedback` | 保存结果评分与建议 |
| GET | `/api/health` | 服务和模型状态 |
| GET | `/api/metrics` | 请求量、错误量、平均耗时 |

完整定义见 [API 文档](docs/API.md) 或启动后的 Swagger。

## 项目结构

```text
AIC/
├── backend/
│   ├── app/
│   │   ├── api/                 # FastAPI 路由
│   │   ├── core/                # 配置、数据库、限流与监控
│   │   ├── models/              # SQLAlchemy 模型
│   │   ├── schemas/             # Pydantic 请求/响应
│   │   └── services/            # AI、Prompt、事实校验、缓存、业务层
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   └── styles/
│   ├── Dockerfile
│   └── nginx.conf
├── docs/
├── postman/
└── docker-compose.yml
```

## 测试与构建

```bash
cd backend
pytest

cd ../frontend
npm run build
```

或：

```bash
make test
```

## 隐私与事实边界

- 禁止输入游客姓名、手机号、身份证号、邮箱、住址、生物识别信息、画像或行为轨迹；
- 命中隐私规则后直接返回 `422`，不会调用模型、写入历史或进入缓存；
- SQLite 会保存已脱敏原文、生成内容和事实报告，以实现历史记录；
- 自动准确率只表示“生成内容与输入原文一致”，不代表外部世界中的票价、开放时间仍然有效；
- 最终发布必须经过景区责任人、品牌和版权审核。

## 团队协作

四人 6 小时分工、文件归属与并行时间线见 [TEAM-TASKS.md](docs/TEAM-TASKS.md)。

## License

MIT
