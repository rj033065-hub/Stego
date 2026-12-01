from pathlib import Path
from typing import List, Optional, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI-Powered Steganography Platform"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    ALLOWED_ORIGINS: Union[str, List[str]] = "http://localhost:3000,http://127.0.0.1:3000"

    # Analysis Tools Configuration
    EXIFTOOL_PATH: Optional[str] = None
    ZSTEG_PATH: Optional[str] = None
    STEGHIDE_PATH: Optional[str] = None
    ANALYSIS_TIMEOUT_SECONDS: int = 15
    MAX_ANALYSIS_OUTPUT_BYTES: int = 100_000  # 100 KB max output capture

    # Request size limit (bytes) – protects against oversized uploads
    MAX_REQUEST_SIZE: int = 30 * 1024 * 1024  # 30 MiB default

    # Simple rate‑limit configuration (per‑IP, per endpoint)
    RATE_LIMIT_WINDOW_SECONDS: int = 60  # time window for counting requests
    RATE_LIMIT_MAX_REQUESTS: int = 20    # max requests per window for sensitive endpoints

    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_MODEL: str = "openai/gpt-4.1-mini"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    @field_validator("ALLOWED_ORIGINS", mode="after")
    @classmethod
    def parse_allowed_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()
