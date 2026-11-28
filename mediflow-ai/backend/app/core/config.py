"""Application configuration. Every secret comes from the environment."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "MediFlow AI"
    environment: str = "development"
    demo_mode: bool = True
    api_prefix: str = "/api"

    # PostgreSQL in production, SQLite fallback for a zero-setup local demo.
    database_url: str = "sqlite:///./mediflow.db"
    auto_create_tables: bool = True
    seed_on_startup: bool = True

    cors_origins: str = "http://localhost:5173,http://localhost:4173,http://127.0.0.1:5173"

    # Gemini (optional). Without a key the assistant runs the labelled rule engine.
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"

    # Staff auth
    jwt_secret: str = "change-me-in-env-mediflow-demo-secret"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 480
    staff_email: str = "reception@mediflow.demo"
    staff_password: str = "MediFlow#2026"
    staff_name: str = "Demo Receptionist"

    hospital_name: str = "MediFlow General Hospital"
    hospital_timezone: str = "Asia/Kolkata"
    hospital_phone: str = "+91 80 4000 1234"
    hospital_address: str = "12 Health Avenue, Bengaluru 560001 (fictional)"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def ai_provider(self) -> str:
        return "gemini" if self.gemini_api_key else "demo-rules"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
