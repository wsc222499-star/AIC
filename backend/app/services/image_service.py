import asyncio
import base64
import logging
from dataclasses import dataclass

import httpx

from app.core.config import Settings, settings
from app.services.ai_service import AIServiceError


logger = logging.getLogger(__name__)


@dataclass
class GeneratedImage:
    image_url: str
    provider: str
    model: str


def _demo_image(size: str) -> str:
    width, height = (int(part) for part in size.split("x"))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
  width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop stop-color="#f9d9df"/><stop offset="1" stop-color="#fff7e9"/>
  </linearGradient>
  <linearGradient id="hill" x1="0" y1="0" x2="1" y2="1">
    <stop stop-color="#507c68"/><stop offset="1" stop-color="#234c43"/>
  </linearGradient>
</defs>
<rect width="100%" height="100%" fill="url(#sky)"/>
<circle cx="{width * 0.76:.0f}" cy="{height * 0.23:.0f}"
  r="{min(width, height) * 0.09:.0f}" fill="#fff4c7"/>
<path d="M0 {height * 0.68:.0f} Q {width * 0.24:.0f} {height * 0.43:.0f}
  {width * 0.5:.0f} {height * 0.67:.0f} T {width:.0f} {height * 0.58:.0f}
  V {height:.0f} H0Z" fill="#8cae91"/>
<path d="M0 {height * 0.78:.0f} Q {width * 0.3:.0f} {height * 0.57:.0f}
  {width * 0.62:.0f} {height * 0.76:.0f} T {width:.0f} {height * 0.69:.0f}
  V {height:.0f} H0Z" fill="url(#hill)"/>
<rect x="{width * 0.12:.0f}" y="{height * 0.1:.0f}"
  width="{width * 0.76:.0f}" height="{height * 0.16:.0f}"
  rx="24" fill="#fff" fill-opacity=".82"/>
<text x="50%" y="{height * 0.17:.0f}" text-anchor="middle" fill="#7e2345"
  font-size="{max(22, width * 0.036):.0f}" font-family="sans-serif"
  font-weight="700">旅语 AI · 生图预览</text>
<text x="50%" y="{height * 0.22:.0f}" text-anchor="middle" fill="#77696e"
  font-size="{max(14, width * 0.02):.0f}" font-family="sans-serif">
  配置图片模型后生成正式素材
</text>
</svg>"""
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


class ImageService:
    def __init__(self, config: Settings = settings):
        self.config = config

    async def _generate_online(self, prompt: str, size: str, quality: str) -> GeneratedImage:
        payload = {
            "model": self.config.image_model,
            "prompt": prompt,
            "size": size,
            "quality": quality,
            "n": 1,
        }
        headers = {
            "Authorization": f"Bearer {self.config.image_api_key}",
            "Content-Type": "application/json",
        }
        last_error: Exception | None = None
        for attempt in range(self.config.ai_max_retries + 1):
            try:
                async with httpx.AsyncClient(
                    timeout=self.config.image_timeout_seconds
                ) as client:
                    response = await client.post(
                        self.config.image_url, json=payload, headers=headers
                    )
                    response.raise_for_status()
                    item = response.json()["data"][0]
                    if item.get("b64_json"):
                        image_url = f"data:image/png;base64,{item['b64_json']}"
                    elif item.get("url"):
                        image_url = item["url"]
                    else:
                        raise AIServiceError("图片模型未返回可用图片")
                    return GeneratedImage(
                        image_url=image_url,
                        provider=self.config.image_provider,
                        model=self.config.image_model,
                    )
            except (httpx.HTTPError, KeyError, IndexError, TypeError, AIServiceError) as exc:
                last_error = exc
                status = (
                    exc.response.status_code
                    if isinstance(exc, httpx.HTTPStatusError)
                    else None
                )
                retryable = status is None or status == 429 or status >= 500
                if attempt >= self.config.ai_max_retries or not retryable:
                    break
                await asyncio.sleep(0.5 * (2**attempt))
        raise AIServiceError(f"图片模型调用失败：{last_error}")

    async def generate(self, prompt: str, size: str, quality: str) -> GeneratedImage:
        if not self.config.image_enabled:
            return GeneratedImage(
                image_url=_demo_image(size),
                provider="demo",
                model="local-preview",
            )
        try:
            return await self._generate_online(prompt, size, quality)
        except AIServiceError:
            logger.exception("在线图片生成失败")
            if not self.config.image_allow_demo_fallback:
                raise
            return GeneratedImage(
                image_url=_demo_image(size),
                provider="demo-fallback",
                model="local-preview",
            )
