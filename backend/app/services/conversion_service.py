import json
import time
from datetime import datetime, timezone
from typing import Optional
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import ConversionRecord, FeedbackRecord
from app.schemas import (
    ConvertRequest,
    ConvertResponse,
    FactItem,
    FeedbackCreate,
    FeedbackResponse,
    HistoryItem,
    HistoryResponse,
    ValidationReport,
)
from app.services.ai_service import AIService
from app.services.cache import TTLCache
from app.services.fact_service import enforce_privacy, extract_facts, verify_outputs


cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
ai_service = AIService(settings)


def selected_platforms(platform: str) -> list[str]:
    return (
        ["xiaohongshu", "video", "moments"]
        if platform == "all"
        else [platform]
    )


def _to_response(record: ConversionRecord, cached: bool = False) -> ConvertResponse:
    return ConvertResponse(
        id=record.id,
        outputs=json.loads(record.outputs_json),
        facts=json.loads(record.facts_json),
        validation=json.loads(record.validation_json),
        provider=record.provider,
        model=record.model,
        duration_ms=record.duration_ms,
        created_at=record.created_at,
        cached=cached,
    )


async def convert_content(payload: ConvertRequest, db: Session) -> ConvertResponse:
    enforce_privacy(payload.source_text)
    cache_payload = payload.model_dump(mode="json")
    key = cache.key_for(cache_payload)
    cached_response = cache.get(key)
    if cached_response:
        cached_response["cached"] = True
        return ConvertResponse.model_validate(cached_response)

    started = time.perf_counter()
    facts = extract_facts(payload.source_text)
    generated = await ai_service.generate(
        platforms=selected_platforms(payload.platform.value),
        source_text=payload.source_text,
        facts=facts,
        audience=payload.audience,
        goal=payload.goal,
        tone=payload.tone,
        video_duration=payload.video_duration.value,
    )
    validation_data = verify_outputs(payload.source_text, generated.outputs)
    duration_ms = round((time.perf_counter() - started) * 1000)
    created_at = datetime.now(timezone.utc)
    record_id = str(uuid4())

    response = ConvertResponse(
        id=record_id,
        outputs=generated.outputs,
        facts=[FactItem.model_validate(item) for item in facts],
        validation=ValidationReport.model_validate(validation_data),
        provider=generated.provider,
        model=generated.model,
        duration_ms=duration_ms,
        created_at=created_at,
        cached=False,
    )

    if settings.save_history:
        record = ConversionRecord(
            id=record_id,
            source_text=payload.source_text,
            platform=payload.platform.value,
            outputs_json=json.dumps(generated.outputs, ensure_ascii=False),
            facts_json=json.dumps(facts, ensure_ascii=False),
            validation_json=json.dumps(validation_data, ensure_ascii=False),
            provider=generated.provider,
            model=generated.model,
            duration_ms=duration_ms,
            created_at=created_at,
        )
        db.add(record)
        db.commit()

    cache.set(key, response.model_dump(mode="json"))
    return response


def get_history(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    platform: Optional[str] = None,
) -> HistoryResponse:
    filters = []
    if platform and platform != "all":
        filters.append(ConversionRecord.platform == platform)
    total = db.scalar(select(func.count()).select_from(ConversionRecord).where(*filters)) or 0
    records = (
        db.scalars(
            select(ConversionRecord)
            .where(*filters)
            .order_by(ConversionRecord.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .all()
    )
    items = [
        HistoryItem(
            **_to_response(record).model_dump(),
            source_text=record.source_text,
            platform=record.platform,
        )
        for record in records
    ]
    return HistoryResponse(items=items, total=total, page=page, page_size=page_size)


def create_feedback(
    payload: FeedbackCreate, db: Session
) -> FeedbackResponse | None:
    conversion = db.get(ConversionRecord, payload.conversion_id)
    if conversion is None:
        return None
    feedback = FeedbackRecord(
        conversion_id=payload.conversion_id,
        platform=payload.platform.value,
        rating=payload.rating,
        comment=payload.comment.strip(),
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return FeedbackResponse.model_validate(feedback)

