"""OpenAI-style local API routes."""
from __future__ import annotations

import json
import platform
import time
import uuid
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import get_settings
from app.core.errors import ModelLoadError, ModelNotReadyError
from app.model.manager import model_manager
from app.model.metadata import get_metadata
from app.schemas.chat import ChatCompletionRequest, ModelLoadResponse, StopRequest

router = APIRouter()
STARTED = time.time()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/v1/status")
async def status() -> dict[str, Any]:
    return {**model_manager.status(), "uptime_seconds": int(time.time() - STARTED)}


@router.get("/v1/model/info")
async def model_info() -> dict[str, Any]:
    return await get_metadata()


@router.get("/v1/models")
async def models() -> dict[str, Any]:
    return {"object": "list", "data": [{"id": get_settings().adapter_repo_id, "object": "model"}]}


@router.get("/v1/system")
async def system() -> dict[str, Any]:
    try:
        import torch
        accelerator = "cuda" if torch.cuda.is_available() else (
            "mps" if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available() else "cpu")
        if accelerator == "cuda":
            free, total = torch.cuda.mem_get_info(0)
        elif accelerator == "mps":
            free, total = None, None
        else:
            free, total = None, None
        torch_version = torch.__version__
    except ImportError:
        accelerator, free, total, torch_version = "not-installed", None, None, None
    return {"platform": platform.platform(), "python": platform.python_version(),
            "accelerator": accelerator, "accelerator_memory_free_bytes": free,
            "accelerator_memory_total_bytes": total, "torch_version": torch_version}


@router.post("/v1/model/load", response_model=ModelLoadResponse)
async def load_model() -> dict[str, Any]:
    try:
        state = await model_manager.load()
    except ModelLoadError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    return {**state, "message": "Model loaded; the short inference check passed"}


@router.post("/v1/model/cancel")
async def cancel_model_load() -> dict[str, bool]:
    return {"cancellation_requested": model_manager.cancel_load()}


@router.post("/v1/chat/stop")
async def stop(request: StopRequest) -> dict[str, Any]:
    return {"request_id": request.request_id, "stopped": model_manager.stop(request.request_id)}


@router.post("/v1/chat/completions")
async def chat(request: ChatCompletionRequest) -> Any:
    settings = get_settings()
    if len(request.messages) > settings.max_history_messages:
        raise HTTPException(413, detail="Too many messages in request")
    if sum(len(message.content) for message in request.messages) > settings.max_input_chars:
        raise HTTPException(413, detail="Request exceeds configured input limit")
    request_id = request.request_id or str(uuid.uuid4())
    payload = [message.model_dump() for message in request.messages]
    try:
        result = await model_manager.generate(payload, request_id=request_id, stream=request.stream,
                     temperature=request.temperature, top_p=request.top_p,
                     max_tokens=min(request.max_tokens, settings.max_new_tokens))
    except ModelNotReadyError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    if request.stream:
        async def events():
            try:
                async for token in result:
                    chunk = {"id": request_id, "object": "chat.completion.chunk", "created": int(time.time()),
                             "model": model_manager.status().get("model_id"),
                             "choices": [{"index": 0, "delta": {"content": token}, "finish_reason": None}]}
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as exc:
                yield f"data: {json.dumps({'error': {'message': str(exc)}})}\n\n"
        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
    return {"id": request_id, "object": "chat.completion", "created": int(time.time()),
            "model": model_manager.status().get("model_id"),
            "choices": [{"index": 0, "message": {"role": "assistant", "content": result},
                         "finish_reason": "stop"}]}
