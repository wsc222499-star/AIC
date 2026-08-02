import asyncio
import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.observability import SlidingWindowRateLimiter, metrics
from app.schemas import (
    ConvertRequest,
    ConvertResponse,
    FeedbackCreate,
    FeedbackResponse,
    HistoryResponse,
    ImageGenerateRequest,
    ImageGenerateResponse,
)
from app.schemas.conversion import HealthResponse
from app.services.conversion_service import (
    convert_content,
    create_feedback,
    get_history,
)
from app.services.fact_service import enforce_privacy
from app.services.image_service import ImageService


router = APIRouter()
rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_per_minute)
image_service = ImageService()


def rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    rate_limiter.check(client)


def sse(event: str, data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False, default=str)
    return f"event: {event}\ndata: {payload}\n\n"


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version="1.0.0",
        provider=settings.ai_provider if settings.ai_enabled else "demo",
        model=settings.ai_model or None,
        ai_enabled=settings.ai_enabled,
    )


@router.get("/metrics", tags=["system"])
def application_metrics() -> dict:
    return metrics.snapshot()


@router.post(
    "/convert",
    response_model=ConvertResponse,
    tags=["conversion"],
    summary="将官方讲解词转换为平台内容",
)
async def convert(
    payload: ConvertRequest,
    _: None = Depends(rate_limit),
    db: Session = Depends(get_db),
) -> ConvertResponse:
    return await convert_content(payload, db)


@router.post(
    "/convert/stream",
    tags=["conversion"],
    summary="使用 SSE 流式返回转换进度与内容",
)
async def convert_stream(
    payload: ConvertRequest,
    request: Request,
    _: None = Depends(rate_limit),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    enforce_privacy(payload.source_text)

    async def event_generator():
        try:
            yield sse("progress", {"stage": "facts", "message": "正在提取并锁定原文事实"})
            response = await convert_content(payload, db)
            yield sse(
                "progress",
                {"stage": "generation", "message": "平台内容已生成，正在流式呈现"},
            )
            for platform, content in response.outputs.items():
                yield sse("platform", {"platform": platform})
                for index in range(0, len(content), 10):
                    if await request.is_disconnected():
                        return
                    yield sse(
                        "chunk",
                        {"platform": platform, "content": content[index : index + 10]},
                    )
                    await asyncio.sleep(0.008)
            yield sse("complete", response.model_dump(mode="json"))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            yield sse("error", {"message": str(exc) or "生成失败"})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.post(
    "/images/generate",
    response_model=ImageGenerateResponse,
    tags=["images"],
    summary="根据提示词生成文旅宣传图片",
)
async def generate_image(
    payload: ImageGenerateRequest,
    _: None = Depends(rate_limit),
) -> ImageGenerateResponse:
    enforce_privacy(payload.prompt)
    result = await image_service.generate(
        payload.prompt,
        payload.size.value,
        payload.quality.value,
    )
    return ImageGenerateResponse(
        image_url=result.image_url,
        prompt=payload.prompt,
        provider=result.provider,
        model=result.model,
        size=payload.size,
        quality=payload.quality,
        created_at=datetime.now(timezone.utc),
    )


@router.get("/history", response_model=HistoryResponse, tags=["history"])
def history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    platform: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> HistoryResponse:
    if platform not in {None, "all", "xiaohongshu", "video", "moments"}:
        raise HTTPException(status_code=400, detail="不支持的 platform")
    return get_history(db, page, page_size, platform)


@router.post(
    "/feedback",
    response_model=FeedbackResponse,
    status_code=201,
    tags=["feedback"],
)
def feedback(
    payload: FeedbackCreate,
    _: None = Depends(rate_limit),
    db: Session = Depends(get_db),
) -> FeedbackResponse:
    result = create_feedback(payload, db)
    if result is None:
        raise HTTPException(status_code=404, detail="转换记录不存在")
    return result
