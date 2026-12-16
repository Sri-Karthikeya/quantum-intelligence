"""HTTP request and response models."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=24_000)

    @field_validator("content")
    @classmethod
    def reject_blank_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content cannot be blank")
        return value


class ChatCompletionRequest(BaseModel):
    model: str | None = None
    messages: list[ChatMessage] = Field(min_length=1, max_length=100)
    stream: bool = False
    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.9, gt=0, le=1)
    max_tokens: int = Field(default=1_024, ge=1, le=8_192)
    request_id: str | None = Field(default=None, min_length=1, max_length=100)


class StopRequest(BaseModel):
    request_id: str = Field(min_length=1, max_length=100)


class ModelLoadResponse(BaseModel):
    status: str
    model_id: str
    base_model_id: str | None = None
    adapter_revision: str | None = None
    base_revision: str | None = None
    architecture: str | None = None
    runtime_device: str | None = None
    parameter_dtype: str | None = None
    adapter_runtime_dtype: str | None = None
    processor_class: str | None = None
    tokenizer_class: str | None = None
    transformers_version: str | None = None
    peft_version: str | None = None
    checkpoint_bytes: int | None = None
    estimated_load_memory_bytes: int | None = None
    loaded_files: list[str] = Field(default_factory=list)
    inference_test: dict[str, str] | None = None
    message: str
