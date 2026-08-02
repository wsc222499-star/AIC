import base64

import httpx
import pytest

from app.core.config import Settings
from app.services.image_service import ImageService


@pytest.mark.asyncio
async def test_online_image_generation_parses_base64(monkeypatch):
    captured = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = request.content
        return httpx.Response(
            200,
            json={"data": [{"b64_json": base64.b64encode(b"png").decode()}]},
            request=request,
        )

    transport = httpx.MockTransport(handler)
    original_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        return original_client(transport=transport, timeout=kwargs.get("timeout"))

    monkeypatch.setattr("app.services.image_service.httpx.AsyncClient", client_factory)
    config = Settings(
        image_provider="openai",
        image_api_key="secret",
        image_model="gpt-image-2",
        image_allow_demo_fallback=False,
    )

    result = await ImageService(config).generate(
        "一幅适合文旅宣传的自然风景摄影作品",
        "1536x1024",
        "high",
    )

    assert result.provider == "openai"
    assert result.model == "gpt-image-2"
    encoded = base64.b64encode(b"png").decode()
    assert result.image_url == f"data:image/png;base64,{encoded}"
    assert captured["url"] == "https://api.openai.com/v1/images/generations"
    assert captured["authorization"] == "Bearer secret"
    assert b'"quality":"high"' in captured["body"]
