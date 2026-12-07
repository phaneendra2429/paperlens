import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel


def _load_dotenv() -> None:
    env_path = Path(".env")
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def _bool_env(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = "PaperLens API"
    db_path: str = "./data/paperlens.db"
    storage_backend: str = "local"
    local_storage_dir: str = "./data/storage"

    # Ephemeral VPS protections
    paper_ttl_minutes: int = 120
    reaper_interval_seconds: int = 300
    max_pdf_size_mb: int = 20
    max_pdf_pages: int = 80
    max_total_storage_mb: int = 2048

    # Rate limits
    rate_limit_enabled: bool = True
    rate_limit_uploads_per_hour: int = 5
    rate_limit_tutor_per_hour: int = 40

    # AI / Extraction
    extractor_backend: str = "pymupdf"
    llm_provider: str = "auto"
    openai_api_key: Optional[str] = None
    openai_model_fast: str = "gpt-4o-mini"
    openai_model_strong: str = "gpt-4o"

    # Jobs & CORS
    job_backend: str = "inprocess"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv()
    cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return Settings(
        db_path=os.getenv("SQLITE_DB_PATH", "./data/paperlens.db"),
        storage_backend=os.getenv("STORAGE_BACKEND", "local"),
        local_storage_dir=os.getenv("LOCAL_STORAGE_DIR", "./data/storage"),
        paper_ttl_minutes=int(os.getenv("PAPER_TTL_MINUTES", "120")),
        reaper_interval_seconds=int(os.getenv("REAPER_INTERVAL_SECONDS", "300")),
        max_pdf_size_mb=int(os.getenv("MAX_PDF_SIZE_MB", "20")),
        max_pdf_pages=int(os.getenv("MAX_PDF_PAGES", "80")),
        max_total_storage_mb=int(os.getenv("MAX_TOTAL_STORAGE_MB", "2048")),
        rate_limit_enabled=_bool_env("RATE_LIMIT_ENABLED", True),
        rate_limit_uploads_per_hour=int(os.getenv("RATE_LIMIT_UPLOADS_PER_HOUR", "5")),
        rate_limit_tutor_per_hour=int(os.getenv("RATE_LIMIT_TUTOR_PER_HOUR", "40")),
        extractor_backend=os.getenv("EXTRACTOR_BACKEND", "pymupdf"),
        llm_provider=os.getenv("LLM_PROVIDER", "auto"),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model_fast=os.getenv("OPENAI_MODEL_FAST", "gpt-4o-mini"),
        openai_model_strong=os.getenv("OPENAI_MODEL_STRONG", "gpt-4o"),
        job_backend=os.getenv("JOB_BACKEND", "inprocess"),
        redis_url=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        cors_origins=[o.strip() for o in cors_raw.split(",") if o.strip()],
    )
