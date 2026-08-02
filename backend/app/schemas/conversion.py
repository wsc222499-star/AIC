from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PlatformType(str, Enum):
    all = "all"
    xiaohongshu = "xiaohongshu"
    video = "video"
    moments = "moments"


class VideoDuration(str, Enum):
    short = "15s"
    long = "60s"


class ConvertRequest(BaseModel):
    source_text: str = Field(min_length=30, max_length=12_000)
    platform: PlatformType = PlatformType.all
    audience: str = Field(default="年轻游客", max_length=40)
    goal: str = Field(default="收藏种草", max_length=40)
    tone: str = Field(default="自然松弛", max_length=40)
    video_duration: VideoDuration = VideoDuration.short

    @field_validator("source_text")
    @classmethod
    def clean_source(cls, value: str) -> str:
        cleaned = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        if len(cleaned) < 30:
            raise ValueError("讲解词至少需要 30 个字符")
        return cleaned


class FactItem(BaseModel):
    id: str
    type: str
    label: str
    value: str
    start: int
    end: int
    critical: bool = True


class SuspiciousFact(BaseModel):
    platform: str
    type: str
    value: str
    context: str
    reason: str


class ValidationReport(BaseModel):
    publishable: bool
    accuracy: float
    critical_error_count: int
    suspicious_facts: List[SuspiciousFact] = Field(default_factory=list)
    used_fact_count: int = 0
    source_fact_count: int = 0


class ConvertResponse(BaseModel):
    id: str
    outputs: Dict[str, str]
    facts: List[FactItem]
    validation: ValidationReport
    provider: str
    model: str
    duration_ms: int
    created_at: datetime
    cached: bool = False


class HistoryItem(ConvertResponse):
    source_text: str
    platform: str


class HistoryResponse(BaseModel):
    items: List[HistoryItem]
    total: int
    page: int
    page_size: int


class FeedbackCreate(BaseModel):
    conversion_id: str
    platform: PlatformType
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=1000)

    @field_validator("platform")
    @classmethod
    def platform_must_be_specific(cls, value: PlatformType) -> PlatformType:
        if value == PlatformType.all:
            raise ValueError("反馈必须选择具体平台")
        return value


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    conversion_id: str
    platform: str
    rating: int
    comment: str
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    version: str
    provider: str
    model: Optional[str]
    ai_enabled: bool


class ImageSize(str, Enum):
    square = "1024x1024"
    landscape = "1536x1024"
    portrait = "1024x1536"


class ImageQuality(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class ImageGenerateRequest(BaseModel):
    prompt: str = Field(min_length=10, max_length=2000)
    size: ImageSize = ImageSize.portrait
    quality: ImageQuality = ImageQuality.medium

    @field_validator("prompt")
    @classmethod
    def clean_prompt(cls, value: str) -> str:
        cleaned = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        if len(cleaned) < 10:
            raise ValueError("生图提示词至少需要 10 个字符")
        return cleaned


class ImageGenerateResponse(BaseModel):
    image_url: str
    prompt: str
    provider: str
    model: str
    size: ImageSize
    quality: ImageQuality
    created_at: datetime
