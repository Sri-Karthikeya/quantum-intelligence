"""Architecture-aware PEFT loader, called only from the explicit load endpoint."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.model.inspection import file_entry, parse_adapter_config, select_model_architecture
from app.model.memory import accelerator_memory, check_memory_capacity, estimate_checkpoint_bytes, host_memory
from app.model.metadata import _complete_file_sizes


def _load_metadata_files(settings: Settings) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], Any, Any]:
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi(token=settings.token_value)
    adapter_info = api.model_info(settings.adapter_repo_id, revision=settings.adapter_revision, files_metadata=True)
    path = hf_hub_download(settings.adapter_repo_id, "adapter_config.json", revision=adapter_info.sha or settings.adapter_revision,
                           token=settings.token_value, cache_dir=str(settings.model_cache_dir))
    adapter = json.loads(Path(path).read_text(encoding="utf-8"))
    repo_config_path = hf_hub_download(settings.adapter_repo_id, "config.json",
                                       revision=adapter_info.sha or settings.adapter_revision,
                                       token=settings.token_value, cache_dir=str(settings.model_cache_dir))
    repo_config = json.loads(Path(repo_config_path).read_text(encoding="utf-8"))
    info = api.model_info(adapter.get("base_model_name_or_path", ""),
                          revision=adapter.get("revision") or "main", files_metadata=True)
    cfg_path = hf_hub_download(adapter["base_model_name_or_path"], "config.json", revision=info.sha or "main",
                               token=settings.token_value, cache_dir=str(settings.model_cache_dir))
    return adapter, repo_config, json.loads(Path(cfg_path).read_text(encoding="utf-8")), adapter_info, info


def _supported_multimodal_architectures(transformers: Any, config: Any) -> set[str]:
    auto = getattr(transformers, "AutoModelForMultimodalLM", None)
    if auto is None:
        raise RuntimeError(
            f"Transformers {transformers.__version__} does not provide AutoModelForMultimodalLM; "
            "install a release that supports this multimodal architecture."
        )
    mapping = getattr(auto, "_model_mapping", None)
    if mapping is None:
        raise RuntimeError("Installed Transformers does not expose AutoModelForMultimodalLM mapping")
    try:
        model_class = mapping[type(config)]
    except (KeyError, TypeError) as exc:
        raise RuntimeError(f"Transformers {transformers.__version__} has no multimodal model mapping for {type(config).__name__}") from exc
    classes = model_class if isinstance(model_class, tuple) else (model_class,)
    return {candidate.__name__ for candidate in classes}


def load_adapter(settings: Settings, cancelled: threading.Event) -> dict[str, Any]:
    try:
        import torch
        import transformers
        import peft
        from peft import PeftModel
    except ImportError as exc:
        raise RuntimeError("Install backend/requirements-model.txt and a compatible PyTorch build before loading") from exc
    from huggingface_hub import HfApi

    if cancelled.is_set():
        raise RuntimeError("Model loading cancelled before repository inspection")
    adapter_config, repo_config_dict, base_config_dict, adapter_info_hub, base_info = _load_metadata_files(settings)
    adapter_info = parse_adapter_config(adapter_config)
    if (repo_config_dict.get("model_type") and base_config_dict.get("model_type")
            and repo_config_dict["model_type"] != base_config_dict["model_type"]):
        raise RuntimeError("Adapter repository config.json and recorded base model disagree on model_type")
    repo_arches = set(repo_config_dict.get("architectures") or [])
    base_arches = set(base_config_dict.get("architectures") or [])
    if repo_arches and base_arches and not (repo_arches & base_arches):
        raise RuntimeError("Adapter repository config.json and base-model config.json declare different architectures")
    safe_adapter_weights = [item for item in (adapter_info_hub.siblings or [])
                            if item.rfilename.endswith(".safetensors") and "adapter_model" in item.rfilename]
    if not safe_adapter_weights:
        raise RuntimeError("The adapter repository has no adapter_model.safetensors file; refusing unsafe or implicit weight-format fallback")
    if not callable(getattr(PeftModel, "from_pretrained", None)):
        raise RuntimeError(f"PEFT {getattr(peft, '__version__', 'unknown')} lacks PeftModel.from_pretrained support")
    peft_task_mapping = getattr(peft, "MODEL_TYPE_TO_PEFT_MODEL_MAPPING", {})
    peft_wrapper = peft_task_mapping.get("CAUSAL_LM")
    if peft_wrapper is None or not callable(getattr(peft_wrapper, "from_pretrained", None)):
        raise RuntimeError(
            f"PEFT {getattr(peft, '__version__', 'unknown')} does not expose its CAUSAL_LM wrapper mapping; "
            "this adapter cannot be verified as compatible with the installed PEFT runtime."
        )
    if settings.base_model_id and settings.base_model_id != adapter_info["base_model_name_or_path"]:
        raise RuntimeError("HF_BASE_MODEL conflicts with adapter_config.json base_model_name_or_path")

    auto_config = transformers.AutoConfig.from_pretrained(
        adapter_info["base_model_name_or_path"], trust_remote_code=False,
        revision=base_info.sha or "main", token=settings.token_value,
        cache_dir=str(settings.model_cache_dir),
    )
    if auto_config.model_type != base_config_dict.get("model_type"):
        raise RuntimeError("Base config changed during inspection; retry metadata inspection before loading")
    supported = _supported_multimodal_architectures(transformers, auto_config)
    architecture = select_model_architecture(base_config_dict, supported)
    architecture_class = transformers.AutoModelForMultimodalLM._model_mapping[type(auto_config)]
    architecture_classes = architecture_class if isinstance(architecture_class, tuple) else (architecture_class,)
    selected_class = next((item for item in architecture_classes if item.__name__ == architecture), None)
    if selected_class is None or not callable(getattr(selected_class, "generate", None)):
        raise RuntimeError(f"Selected multimodal architecture {architecture} does not expose text generation")
    if cancelled.is_set():
        raise RuntimeError("Model loading cancelled before weight loading")

    adapter_files = [file_entry(item) for item in (adapter_info_hub.siblings or [])]
    base_files = [file_entry(item) for item in (base_info.siblings or [])]
    _complete_file_sizes(settings.adapter_repo_id, adapter_info_hub.sha or settings.adapter_revision,
                         adapter_files, settings.token_value)
    _complete_file_sizes(adapter_info["base_model_name_or_path"], base_info.sha or "main",
                         base_files, settings.token_value)
    base_checkpoint_bytes = estimate_checkpoint_bytes(base_files)
    adapter_checkpoint_bytes = estimate_checkpoint_bytes(adapter_files)
    checkpoint_bytes = (base_checkpoint_bytes + adapter_checkpoint_bytes
                        if base_checkpoint_bytes is not None and adapter_checkpoint_bytes is not None else None)
    host = host_memory()
    accelerator = accelerator_memory(torch)
    required_bytes, available_capacity = check_memory_capacity(
        checkpoint_bytes or None, host["available_bytes"], accelerator["free_bytes"])
    device_map: str | None = "auto" if torch.cuda.is_available() else None
    dtype = "auto"
    try:
        base = transformers.AutoModelForMultimodalLM.from_pretrained(
            adapter_info["base_model_name_or_path"], config=auto_config,
            revision=base_info.sha or "main", cache_dir=str(settings.model_cache_dir),
            token=settings.token_value, device_map=device_map, dtype=dtype,
            trust_remote_code=False, use_safetensors=True,
        )
        if accelerator["device"] == "Apple Metal (MPS)":
            base = base.to("mps")
        if cancelled.is_set():
            del base
            raise RuntimeError("Model load cancellation requested. The current Hub download/load step completed before cancellation.")
        processor = transformers.AutoProcessor.from_pretrained(
            adapter_info["base_model_name_or_path"], revision=base_info.sha or "main",
            cache_dir=str(settings.model_cache_dir), token=settings.token_value, trust_remote_code=False,
        )
        if not getattr(processor, "tokenizer", None):
            raise RuntimeError("The base model processor did not provide a tokenizer")
        model = PeftModel.from_pretrained(
            base, settings.adapter_repo_id, revision=adapter_info_hub.sha or settings.adapter_revision,
            cache_dir=str(settings.model_cache_dir), token=settings.token_value,
            is_trainable=False, autocast_adapter_dtype=False,
        )
        if cancelled.is_set():
            raise RuntimeError("Model load cancellation requested. The current Hub download/load step completed before cancellation.")
        model.eval()
        processor.tokenizer.padding_side = "left"
        if processor.tokenizer.pad_token_id is None:
            processor.tokenizer.pad_token = processor.tokenizer.eos_token

        # A real, short generation check gates the ready state; no success is reported before this returns.
        probe = [{"role": "user", "content": [{"type": "text", "text": "Reply with the single word ready."}]}]
        try:
            inputs = processor.apply_chat_template(probe, tokenize=True, add_generation_prompt=True,
                         return_dict=True, return_tensors="pt", enable_thinking=False)
        except TypeError:
            inputs = processor.apply_chat_template(probe, tokenize=True, add_generation_prompt=True,
                         return_dict=True, return_tensors="pt")
        device = getattr(model, "device", next(model.parameters()).device)
        inputs = inputs.to(device)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=8, do_sample=False,
                                    pad_token_id=processor.tokenizer.pad_token_id)
        probe_output = processor.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True).strip()
        if not probe_output:
            raise RuntimeError("The test prompt produced an empty response")
        vram = torch.cuda.mem_get_info(0) if torch.cuda.is_available() else None
        weights = [f["rfilename"] for f in (adapter_info_hub.siblings or [])
                   if "adapter_model" in f.rfilename and f.rfilename.endswith(".safetensors")]
        base_weights = [f.rfilename for f in (base_info.siblings or [])
                        if f.rfilename.endswith(".safetensors") and ("model-" in f.rfilename or f.rfilename == "model.safetensors")]
        processor_assets = [f.rfilename for f in (base_info.siblings or [])
                            if ("tokenizer" in f.rfilename.lower() or "processor" in f.rfilename.lower()
                                or "preprocessor" in f.rfilename.lower() or "chat_template" in f.rfilename.lower())
                            and not f.rfilename.endswith((".safetensors", ".bin", ".pt"))]
        return {"model": model, "processor": processor, "adapter_config": adapter_info,
                "base_config": base_config_dict, "repository_config": repo_config_dict,
                "architecture": architecture,
                "base_revision": base_info.sha, "adapter_revision": adapter_info_hub.sha,
                "runtime_device": str(device), "parameter_dtype": str(next(model.parameters()).dtype),
                "processor_class": type(processor).__name__,
                "tokenizer_class": type(processor.tokenizer).__name__,
                "adapter_runtime_dtype": next((str(parameter.dtype) for name, parameter in model.named_parameters()
                                                if "lora_" in name), None),
                "transformers_version": transformers.__version__,
                "peft_version": getattr(peft, "__version__", "unknown"),
                "checkpoint_bytes": checkpoint_bytes or None, "estimated_load_memory_bytes": required_bytes,
                "host_memory": host_memory(), "accelerator": accelerator_memory(torch),
                "cuda_memory_free_bytes_after_load": vram[0] if vram else None,
                "cuda_memory_total_bytes": vram[1] if vram else None,
                "loaded_files": ["adapter_config.json", "config.json", *weights, "config.json (base)",
                                 *base_weights, *processor_assets],
                "inference_test": {"status": "passed", "output": probe_output}}
    except torch.cuda.OutOfMemoryError as exc:
        raise RuntimeError("Insufficient accelerator memory while loading or testing the base model. Free GPU memory, use a larger accelerator, or enable a compatible CPU/offload setup; no quantized substitute was loaded.") from exc
    except MemoryError as exc:
        raise RuntimeError("Insufficient system RAM while loading or testing the base model. Free memory or use hardware with more RAM.") from exc
    except RuntimeError as exc:
        if "out of memory" in str(exc).lower():
            raise RuntimeError(f"Insufficient runtime memory: {exc}. Free RAM/VRAM or use hardware with more capacity.") from exc
        raise
