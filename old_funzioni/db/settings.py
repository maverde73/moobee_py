# settings.py
from __future__ import annotations
from functools import lru_cache
from typing import Optional, Dict, Any
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

class Settings(BaseSettings):
    PG_URL: str 
    PG_SCHEMA: str = "public"
    ECHO_SQL: bool = False
    SSLMODE: Optional[str] = None  # es. "require" per Railway (opzionale se già nell'URL)

    class Config:
        env_file = ".env"              # <-- qui interagisce col file .env
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra="ignore"

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    # Environment > .env (precedenza automatica di BaseSettings)
    return Settings()

@lru_cache(maxsize=1)
def get_engine() -> Engine:
    s = get_settings()
    kwargs: Dict[str, Any] = {"echo": s.ECHO_SQL}

    # Aggiungi connect_args SOLO se serve e SOLO se non è già nell'URL
    if s.SSLMODE and "sslmode=" not in s.PG_URL:
        kwargs["connect_args"] = {"sslmode": s.SSLMODE}

    return create_engine(s.PG_URL, **kwargs)