"""Application settings for LowZAI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Typed configuration loaded from environment variables."""

    app_name: str = os.getenv("APP_NAME", "LowZAI")
    app_env: str = os.getenv("APP_ENV", "development")
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"
    api_prefix: str = os.getenv("API_PREFIX", "/api/v1")
    allowed_origins: tuple[str, ...] = tuple(
        o.strip()
        for o in os.getenv(
            "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"
        ).split(",")
        if o.strip()
    )
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY", "lowzai-dev-secret-change-in-production"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )
    use_mysql: bool = os.getenv("USE_MYSQL", "false").lower() == "true"
    mysql_host: str = os.getenv("MYSQL_HOST", "localhost")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_user: str = os.getenv("MYSQL_USER", "lowzai_user")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "")
    mysql_database: str = os.getenv("MYSQL_DATABASE", "lowzai_db")
    sqlite_path: Path = ROOT_DIR / os.getenv(
        "SQLITE_DB_PATH", "database/lowzai_local.db"
    )
    dataset_dir: Path = ROOT_DIR / os.getenv("DATASET_DIR", "legal_dataset")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gemini-2.5-flash")
    embedding_model: str = os.getenv(
        "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))


settings = Settings()
