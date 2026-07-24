import asyncio
import json
import logging
from dataclasses import dataclass
from typing import AsyncIterator, Iterable

import httpx

from app.core.config import Settings, settings
from app.services.prompt_service import (
    SYSTEM_PROMPT,
    moments_prompt,
    video_prompt,
    xiaohongshu_prompt,
)

logger = logging.getLogger(__name__)


class AIServiceError(RuntimeError):
    pass


@dataclass
class GeneratedContent:
    outputs: dict[str, str]
    provider: str
    model: str


def _fact_values(facts: Iterable[dict], fact_type: str | None = None) -> list[str]:
    return [
        item["value"]
        for item in facts
        if fact_type is None or item["type"] == fact_type
    ]


class AIService:
    def __init__(self, config: Settings = settings):
        self.config = config

    async def _chat(self, user_prompt: str) -> str:
        payload = {
            "model": self.config.ai_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.config.ai_temperature,
        }
        headers = {
            "Authorization": f"Bearer {self.config.ai_api_key}",
            "Content-Type": "application/json",
        }
        last_error: Exception | None = None
        for attempt in range(self.config.ai_max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.config.ai_timeout_seconds) as client:
                    response = await client.post(
                        self.config.chat_url, json=payload, headers=headers
                    )
                    response.raise_for_status()
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    if not isinstance(content, str) or not content.strip():
                        raise AIServiceError("模型返回了空内容")
                    return content.strip()
            except (httpx.HTTPError, KeyError, IndexError, TypeError, AIServiceError) as exc:
                last_error = exc
                if attempt >= self.config.ai_max_retries:
                    break
                await asyncio.sleep(0.4 * (2**attempt))
        raise AIServiceError(f"模型调用失败：{last_error}")

    async def stream_chat(self, user_prompt: str) -> AsyncIterator[str]:
        """提供真实上游流式能力，供需要直通模型 token 的扩展接口使用。"""
        payload = {
            "model": self.config.ai_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.config.ai_temperature,
            "stream": True,
        }
        headers = {
            "Authorization": f"Bearer {self.config.ai_api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=self.config.ai_timeout_seconds) as client:
            async with client.stream(
                "POST", self.config.chat_url, json=payload, headers=headers
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        return
                    try:
                        payload = json.loads(data)
                        token = payload["choices"][0]["delta"].get("content")
                    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
                        continue
                    if token:
                        yield token

    def _demo_xiaohongshu(self, source_text: str, facts: list[dict]) -> str:
        places = _fact_values(facts, "place")
        subject = places[0] if places else "这处风景"
        return f"""🌿 别只路过，{subject}值得慢慢读

姐妹们，真正耐看的旅行内容，不需要靠夸张数据撑场面。

✨ 先看官方讲解词，再感受风景背后的时间与人文
📖 {source_text}
📌 原文硬事实已经锁定，发布前请再核对高亮提示
📷 建议从全景、建筑细节和环境氛围等不同角度组织画面

开放安排请以当天官方公告为准。

#文旅灵感 #景区打卡 #人文旅行 #周末去哪里
封面建议：使用辨识度高的主体景观，标题写“把风景讲出温度”。"""

    def _demo_video(self, source_text: str, facts: list[dict], duration: str) -> str:
        pace = "快速切镜，保留核心事实线" if duration == "15s" else "舒缓推进，给细节留出停顿"
        return f"""黄金开场：先别划走，这段官方讲解词里藏着值得认真看的风景。

完整口播：{source_text}

分镜：
- 开场｜景区主视觉或入口｜语气利落，立即建立地点感
- 主体｜对应讲解词中的建筑与环境细节｜{pace}
- 收束｜回到全景或导览画面｜提醒观众以官方最新公告为准

结尾引导：把这段官方信息收藏好，现场再慢慢对照着看。"""

    def _demo_moments(self, source_text: str, facts: list[dict]) -> str:
        place = (_fact_values(facts, "place") or ["今天的风景"])[0]
        return f"""朋友圈文案：
{place}，不是匆匆看完的一站，而是一段适合慢慢读的官方讲解。
{source_text}

海报金句：让权威内容，也有被看见的温度。

九宫格建议：
1. 主体景观全景
2. 入口与空间关系
3. 建筑轮廓
4. 材质与纹理
5. 原文对应的关键细节
6. 环境层次
7. 导览标识
8. 安静留白画面
9. 全景收束"""

    async def _generate_platform(
        self,
        platform: str,
        source_text: str,
        facts: list[dict],
        audience: str,
        goal: str,
        tone: str,
        video_duration: str,
    ) -> tuple[str, str, str]:
        if platform == "xiaohongshu":
            prompt = xiaohongshu_prompt(source_text, facts, audience, goal, tone)
            demo = self._demo_xiaohongshu(source_text, facts)
        elif platform == "video":
            prompt = video_prompt(
                source_text, facts, audience, goal, tone, video_duration
            )
            demo = self._demo_video(source_text, facts, video_duration)
        else:
            prompt = moments_prompt(source_text, facts, audience, goal, tone)
            demo = self._demo_moments(source_text, facts)

        if not self.config.ai_enabled:
            return demo, "demo", "local-template"
        try:
            return (
                await self._chat(prompt),
                self.config.ai_provider,
                self.config.ai_model,
            )
        except AIServiceError:
            logger.exception("在线模型生成失败")
            if not self.config.ai_allow_demo_fallback:
                raise
            return demo, "demo-fallback", "local-template"

    async def generate(
        self,
        platforms: list[str],
        source_text: str,
        facts: list[dict],
        audience: str,
        goal: str,
        tone: str,
        video_duration: str,
    ) -> GeneratedContent:
        tasks = [
            self._generate_platform(
                platform,
                source_text,
                facts,
                audience,
                goal,
                tone,
                video_duration,
            )
            for platform in platforms
        ]
        results = await asyncio.gather(*tasks)
        outputs = {platform: result[0] for platform, result in zip(platforms, results)}
        providers = {result[1] for result in results}
        models = {result[2] for result in results}
        return GeneratedContent(
            outputs=outputs,
            provider=providers.pop() if len(providers) == 1 else "mixed",
            model=models.pop() if len(models) == 1 else "mixed",
        )

    async def generate_xiaohongshu(self, **kwargs) -> str:
        result = await self.generate(["xiaohongshu"], **kwargs)
        return result.outputs["xiaohongshu"]

    async def generate_video(self, **kwargs) -> str:
        result = await self.generate(["video"], **kwargs)
        return result.outputs["video"]

    async def generate_moments(self, **kwargs) -> str:
        result = await self.generate(["moments"], **kwargs)
        return result.outputs["moments"]
