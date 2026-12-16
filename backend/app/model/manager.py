"""Lazy model manager. The only weight-loading path is an explicit API call."""
from __future__ import annotations

import asyncio
import threading
import uuid
from typing import Any, AsyncIterator

from app.core.config import Settings, get_settings
from app.core.errors import ModelLoadError, ModelNotReadyError
from app.model.loader import load_adapter


class ModelManager:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._model: Any = None
        self._processor: Any = None
        self._state = "unloaded"
        self._error: str | None = None
        self._metadata: dict[str, Any] = {}
        self._active: dict[str, threading.Event] = {}
        self._load_cancel: threading.Event | None = None

    def status(self) -> dict[str, Any]:
        meta = self._metadata
        return {"status": self._state, "model_id": meta.get("repository"),
                "base_model_id": meta.get("base_model_id"), "adapter_revision": meta.get("adapter_revision"),
                "base_revision": meta.get("base_revision"), "architecture": meta.get("architecture"),
                "runtime_device": meta.get("runtime_device"),
                "parameter_dtype": meta.get("parameter_dtype"),
                "adapter_runtime_dtype": meta.get("adapter_runtime_dtype"),
                "processor_class": meta.get("processor_class"),
                "tokenizer_class": meta.get("tokenizer_class"),
                "transformers_version": meta.get("transformers_version"),
                "peft_version": meta.get("peft_version"),
                "host_memory": meta.get("host_memory"), "accelerator": meta.get("accelerator"),
                "checkpoint_bytes": meta.get("checkpoint_bytes"),
                "estimated_load_memory_bytes": meta.get("estimated_load_memory_bytes"),
                "cuda_memory_free_bytes_after_load": meta.get("cuda_memory_free_bytes_after_load"),
                "cuda_memory_total_bytes": meta.get("cuda_memory_total_bytes"),
                "loaded_files": meta.get("loaded_files", []),
                "inference_test": meta.get("inference_test"), "error": self._error}

    async def load(self, settings: Settings | None = None) -> dict[str, Any]:
        settings = settings or get_settings()
        async with self._lock:
            if self._state == "ready":
                return self.status()
            self._state, self._error = "loading", None
            cancellation = threading.Event()
            self._load_cancel = cancellation
            try:
                loaded = await asyncio.to_thread(load_adapter, settings, cancellation)
                self._model, self._processor = loaded.pop("model"), loaded.pop("processor")
                self._metadata = {"repository": settings.adapter_repo_id,
                                  "base_model_id": loaded["adapter_config"]["base_model_name_or_path"], **loaded}
                self._state = "ready"
                return self.status()
            except Exception as exc:
                self._state, self._error = "failed", str(exc)[:1200]
                raise ModelLoadError(self._error) from exc
            finally:
                self._load_cancel = None

    def cancel_load(self) -> bool:
        if self._state != "loading" or self._load_cancel is None:
            return False
        self._load_cancel.set()
        return True

    def stop(self, request_id: str) -> bool:
        event = self._active.get(request_id)
        if not event:
            return False
        event.set()
        return True

    async def generate(self, messages: list[dict[str, str]], *, request_id: str,
                       stream: bool = False, temperature: float = .7, top_p: float = .9,
                       max_tokens: int = 1024) -> AsyncIterator[str] | str:
        if self._state != "ready" or self._model is None or self._processor is None:
            raise ModelNotReadyError("Load the model before sending a chat request")
        if request_id in self._active:
            raise ValueError("A request with this request_id is already generating")
        import torch
        stop_event = threading.Event()
        self._active[request_id] = stop_event
        prompt_messages: list[dict[str, Any]] = [{"role": "system", "content": [
            {"type": "text", "text": "You are Quantum Intelligence, an assistant for quantum computing and related topics. Be accurate and clear. State uncertainty when evidence is missing. Do not reveal private reasoning; provide a concise answer."}
        ]}]
        prompt_messages.extend({"role": message["role"], "content": [{"type": "text", "text": message["content"]}]} for message in messages)
        try:
            processor = self._processor
            try:
                inputs = processor.apply_chat_template(prompt_messages, tokenize=True, add_generation_prompt=True,
                                return_dict=True, return_tensors="pt", enable_thinking=False)
            except TypeError:
                inputs = processor.apply_chat_template(prompt_messages, tokenize=True, add_generation_prompt=True,
                                return_dict=True, return_tensors="pt")
            device = getattr(self._model, "device", None)
            if device is None:
                device = next(self._model.parameters()).device
            inputs = inputs.to(device)
            kwargs = dict(inputs, max_new_tokens=max_tokens, do_sample=temperature > 0,
                          temperature=max(temperature, .01), top_p=top_p,
                          pad_token_id=processor.tokenizer.pad_token_id,
                          eos_token_id=processor.tokenizer.eos_token_id)
            if stream:
                from transformers import StoppingCriteria, StoppingCriteriaList, TextIteratorStreamer
                class StopWhenRequested(StoppingCriteria):
                    def __call__(self, input_ids: Any, scores: Any, **kw: Any) -> bool:
                        return stop_event.is_set()
                streamer = TextIteratorStreamer(processor.tokenizer, skip_prompt=True,
                                                skip_special_tokens=True, timeout=1.0)
                kwargs.update(streamer=streamer,
                              stopping_criteria=StoppingCriteriaList([StopWhenRequested()]))
                worker_error: list[BaseException] = []
                def run_generation() -> None:
                    try:
                        self._model.generate(**kwargs)
                    except BaseException as exc:
                        worker_error.append(exc)
                        streamer.end()
                worker = threading.Thread(target=run_generation, daemon=True)
                worker.start()
                async def chunks() -> AsyncIterator[str]:
                    try:
                        hidden = False
                        buffer = ""
                        while worker.is_alive() or not streamer.text_queue.empty():
                            try:
                                item = await asyncio.to_thread(streamer.text_queue.get, True, .2)
                            except Exception:
                                continue
                            if item is None:
                                break
                            buffer += item
                            while True:
                                if hidden:
                                    end = buffer.find("</think>")
                                    if end < 0:
                                        buffer = buffer[-(len("</think>") - 1):]
                                        break
                                    buffer, hidden = buffer[end + 8:], False
                                    continue
                                start = buffer.find("<think>")
                                if start >= 0:
                                    visible, buffer, hidden = buffer[:start], buffer[start + 7:], True
                                    if visible:
                                        yield visible
                                    continue
                                # Retain a possible split '<think>' prefix so hidden text cannot leak.
                                keep = min(len(buffer), len("<think>") - 1)
                                safe_end = len(buffer) - keep
                                if safe_end > 0:
                                    yield buffer[:safe_end]
                                    buffer = buffer[safe_end:]
                                break
                        if buffer and not hidden:
                            yield buffer
                        if worker_error:
                            raise RuntimeError(f"Generation worker failed: {worker_error[0]}") from worker_error[0]
                    finally:
                        self._active.pop(request_id, None)
                return chunks()
            try:
                output = await asyncio.to_thread(self._model.generate, **kwargs)
                text = processor.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True)
                return _strip_thinking(text).strip()
            finally:
                self._active.pop(request_id, None)
        except Exception:
            self._active.pop(request_id, None)
            raise


def _strip_thinking(text: str) -> str:
    while "<think>" in text and "</think>" in text:
        start, end = text.find("<think>"), text.find("</think>")
        text = text[:start] + text[end + len("</think>"):]
    if "<think>" in text:
        text = text[:text.find("<think>")]
    return text.replace("</think>", "").strip()


model_manager = ModelManager()
