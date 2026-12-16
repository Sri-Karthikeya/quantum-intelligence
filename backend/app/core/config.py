"""Validated runtime settings. No model artifacts are fetched at import or startup."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Quantum Intelligence API"
    app_env: Literal["development", "production", "test"] = Field(
        default="development", validation_alias="APP_ENV"
    )
    adapter_repo_id: str = Field(
        default="karthikeya1212/adaption_quantum_mutation_diagnosis_q",
        validation_alias="HF_MODEL_REPO",
    )
    adapter_revision: str = Field(default="main", validation_alias="HF_MODEL_REVISION")
    base_model_id: str | None = Field(default=None, validation_alias="HF_BASE_MODEL")
    hf_token: SecretStr | None = Field(default=None, validation_alias="HF_TOKEN")
    api_bearer_token: SecretStr | None = Field(default=None, validation_alias="API_BEARER_TOKEN")
    model_cache_dir: Path = Field(default=Path("./model_cache"), validation_alias="MODEL_CACHE_DIR")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"],
        validation_alias="CORS_ORIGINS",
    )
    max_input_chars: int = Field(default=24_000, ge=1_000, le=200_000)
    max_new_tokens: int = Field(default=1_024, ge=1, le=8_192)
    max_history_messages: int = Field(default=24, ge=2, le=100)
    generation_timeout_seconds: int = Field(default=900, ge=30, le=7_200)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                parsed = [part.strip() for part in value.split(",") if part.strip()]
            return parsed
        return value

    @field_validator("adapter_repo_id")
    @classmethod
    def validate_repo_id(cls, value: str) -> str:
        value = value.strip()
        if not value or "/" not in value or value.startswith("/") or value.endswith("/"):
            raise ValueError("HF_MODEL_REPO must be a Hugging Face repository id such as owner/model")
        return value

    @field_validator("base_model_id", mode="before")
    @classmethod
    def normalize_base_model_id(cls, value: object) -> object:
        return value.strip() or None if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_production_cors(self) -> "Settings":
        if self.app_env == "production" and (
            self.api_bearer_token is None or len(self.api_bearer_token.get_secret_value()) < 32
        ):
            raise ValueError("API_BEARER_TOKEN must contain at least 32 characters in production")
        if self.app_env == "production" and "*" in self.cors_origins:
            raise ValueError("Wildcard CORS is not allowed in production")
        return self

    @property
    def token_value(self) -> str | None:
        return self.hf_token.get_secret_value() if self.hf_token else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
