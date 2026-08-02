import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import settings
from app.core.database import Base, engine
from app.core.observability import (
    RateLimitExceeded,
    configure_logging,
    metrics,
)
from app.models import ConversionRecord, FeedbackRecord  # noqa: F401
from app.services.ai_service import AIServiceError
from app.services.fact_service import SensitiveDataError


configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.database_url.startswith("sqlite:///./"):
        Path("data").mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    logger.info(
        "service_started env=%s provider=%s model=%s",
        settings.app_env,
        settings.ai_provider if settings.ai_enabled else "demo",
        settings.ai_model or "local-template",
    )
    yield
    engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description=(
        "输入景区官方讲解词，生成小红书、短视频和朋友圈内容，"
        "生成文旅宣传图片，并执行隐私拦截与事实一致性校验。"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-Id"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id") or str(uuid4())
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
    except Exception:
        latency_ms = (time.perf_counter() - started) * 1000
        metrics.observe(request.url.path, status_code, latency_ms)
        logger.exception(
            "request_failed request_id=%s method=%s path=%s latency_ms=%.2f",
            request_id,
            request.method,
            request.url.path,
            latency_ms,
        )
        raise
    latency_ms = (time.perf_counter() - started) * 1000
    metrics.observe(request.url.path, status_code, latency_ms)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    logger.info(
        "request request_id=%s method=%s path=%s status=%s latency_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        status_code,
        latency_ms,
    )
    return response


@app.exception_handler(SensitiveDataError)
async def sensitive_data_handler(_: Request, exc: SensitiveDataError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "SENSITIVE_DATA_REJECTED",
                "message": str(exc),
                "warnings": exc.warnings,
            }
        },
    )


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(_: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": {"code": "RATE_LIMITED", "message": str(exc)}},
        headers={"Retry-After": "60"},
    )


@app.exception_handler(AIServiceError)
async def ai_error_handler(_: Request, exc: AIServiceError):
    return JSONResponse(
        status_code=502,
        content={"error": {"code": "AI_PROVIDER_ERROR", "message": str(exc)}},
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "请求参数不合法",
                "details": jsonable_encoder(exc.errors()),
            }
        },
    )


app.include_router(router, prefix=settings.api_prefix)
