from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "文旅内容 AI 转换平台"
    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    database_url: str = "sqlite:///./data/aic.db"

    ai_provider: Literal["demo", "openai", "qwen", "wenxin", "custom"] = "demo"
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = ""
    ai_chat_path: str = "/chat/completions"
    ai_timeout_seconds: float = 25.0
    ai_max_retries: int = 2
    ai_temperature: float = 0.7
    ai_allow_demo_fallback: bool = True

    image_provider: Literal["demo", "openai", "custom"] = "demo"
    image_api_key: str = ""
    image_base_url: str = "https://api.openai.com/v1"
    image_model: str = "gpt-image-2"
    image_generation_path: str = "/images/generations"
    image_timeout_seconds: float = 120.0
    image_allow_demo_fallback: bool = True

    rate_limit_per_minute: int = 30
    cache_ttl_seconds: int = 600
    max_source_length: int = 12_000
    save_history: bool = True

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def ai_enabled(self) -> bool:
        return (
            self.ai_provider != "demo"
            and bool(self.ai_api_key.strip())
            and bool(self.ai_model.strip())
        )

    @property
    def chat_url(self) -> str:
        path = self.ai_chat_path if self.ai_chat_path.startswith("/") else f"/{self.ai_chat_path}"
        return f"{self.ai_base_url.rstrip('/')}{path}"

    @property
    def image_enabled(self) -> bool:
        return (
            self.image_provider != "demo"
            and bool(self.image_api_key.strip())
            and bool(self.image_model.strip())
        )

    @property
    def image_url(self) -> str:
        path = (
            self.image_generation_path
            if self.image_generation_path.startswith("/")
            else f"/{self.image_generation_path}"
        )
        return f"{self.image_base_url.rstrip('/')}{path}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
