"""Fetch public Hub metadata and small configuration files only; never fetch weights here."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings
from app.model.inspection import file_entry, parse_model_card_claims
from app.model.memory import estimate_checkpoint_bytes

OWNER_REPORTED_CLAIMS = {
    "training_method": "SFT", "training_epochs": 3, "learning_rate": 0.0003,
    "training_dataset_rows": 86469, "adapter_file": "adapter_model.safetensors",
    "adapter_size_bytes_approx": 170_000_000, "adapter_precision": "FP32",
    "repository_license": "other", "science_win_rate": "33%",
}


def _read_json(path: str | Path) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _as_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    try:
        converted = value.to_dict()
    except (AttributeError, TypeError, ValueError):
        return {}
    return converted if isinstance(converted, dict) else {}


def _complete_file_sizes(repo_id: str, revision: str, files: list[dict[str, Any]], token: str | None) -> None:
    """Use a metadata-only HEAD request if a Hub listing omitted a safetensors size."""
    from huggingface_hub import get_hf_file_metadata, hf_hub_url

    for item in files:
        if item["size_bytes"] is not None or not item["name"].endswith(".safetensors"):
            continue
        try:
            url = hf_hub_url(repo_id, item["name"], revision=revision)
            item["size_bytes"] = get_hf_file_metadata(url, token=token).size
        except Exception:
            # Listing the files and configs is still useful if a HEAD size is unavailable.
            continue


def _fetch(settings: Settings) -> dict[str, Any]:
    """Retrieve repo metadata, adapter/base configs, and README; never download weights."""
    from huggingface_hub import HfApi, hf_hub_download

    api = HfApi(token=settings.token_value)
    repo = api.model_info(settings.adapter_repo_id, revision=settings.adapter_revision, files_metadata=True)
    repo_revision = repo.sha or settings.adapter_revision
    files = [file_entry(item) for item in (repo.siblings or [])]

    adapter_config_path = hf_hub_download(
        settings.adapter_repo_id, "adapter_config.json", revision=repo_revision,
        token=settings.token_value, cache_dir=str(settings.model_cache_dir),
    )
    adapter_config = _read_json(adapter_config_path)
    base_id = adapter_config.get("base_model_name_or_path")
    if not isinstance(base_id, str) or not base_id.strip():
        raise ValueError("adapter_config.json did not include base_model_name_or_path")
    base_id = base_id.strip()

    repo_config_path = hf_hub_download(
        settings.adapter_repo_id, "config.json", revision=repo_revision,
        token=settings.token_value, cache_dir=str(settings.model_cache_dir),
    )
    repo_config = _read_json(repo_config_path)

    card = ""
    card_error: str | None = None
    readme = next((item["name"] for item in files if item["name"].lower() in {"readme.md", "readme"}), None)
    if readme:
        try:
            card_path = hf_hub_download(
                settings.adapter_repo_id, readme, revision=repo_revision,
                token=settings.token_value, cache_dir=str(settings.model_cache_dir),
            )
            card = Path(card_path).read_text(encoding="utf-8")
        except Exception as exc:
            card_error = f"Model card retrieval failed: {type(exc).__name__}: {exc}"
    else:
        card_error = "No README/model card was listed in the repository files."

    requested_base_revision = adapter_config.get("revision") or "main"
    base_repo = api.model_info(base_id, revision=requested_base_revision, files_metadata=True)
    base_revision = base_repo.sha or requested_base_revision
    base_files = [file_entry(item) for item in (base_repo.siblings or [])]
    _complete_file_sizes(settings.adapter_repo_id, repo_revision, files, settings.token_value)
    _complete_file_sizes(base_id, base_revision, base_files, settings.token_value)

    base_config: dict[str, Any] = {}
    base_config_error: str | None = None
    try:
        config_path = hf_hub_download(
            base_id, "config.json", revision=base_revision, token=settings.token_value,
            cache_dir=str(settings.model_cache_dir),
        )
        base_config = _read_json(config_path)
    except Exception as exc:
        base_config_error = f"Base config retrieval failed: {type(exc).__name__}: {exc}"

    adapter_checkpoint_bytes = estimate_checkpoint_bytes(files)
    base_checkpoint_bytes = estimate_checkpoint_bytes(base_files)
    checkpoint_bytes = (
        adapter_checkpoint_bytes + base_checkpoint_bytes
        if adapter_checkpoint_bytes is not None and base_checkpoint_bytes is not None else None
    )
    claims = parse_model_card_claims(card, files)

    return {
        "source": "live", "retrieval_error": None,
        "model_name": settings.adapter_repo_id.rsplit("/", 1)[-1],
        "repository": settings.adapter_repo_id,
        "repository_url": f"https://huggingface.co/{settings.adapter_repo_id}",
        "revision": repo.sha, "last_modified": str(repo.lastModified) if repo.lastModified else None,
        "adapter_config": adapter_config, "base_model_id": base_id,
        "base_revision": base_repo.sha, "base_config": base_config, "repository_config": repo_config,
        "base_config_error": base_config_error,
        "adapter_files": files, "base_files": base_files,
        "claims": claims,
        "claims_note": "Training and evaluation values are claims made in the retrieved model card.",
        "checkpoint_bytes": checkpoint_bytes,
        "estimated_load_memory_bytes": int(checkpoint_bytes * 1.3) if checkpoint_bytes else None,
        "repository_card_data": _as_dict(repo.cardData),
        "base_card_data": _as_dict(base_repo.cardData),
        "model_card": card, "model_card_error": card_error,
    }


def _fallback(settings: Settings, error: str) -> dict[str, Any]:
    cache_path = settings.model_cache_dir / "quantum_intelligence_model_metadata.json"
    if cache_path.exists():
        try:
            result = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(result, dict):
                result["source"] = "cache"
                result["retrieval_error"] = error
                return result
        except (OSError, json.JSONDecodeError):
            pass

    # These values came from the project owner and are explicitly not runtime-verified.
    return {
        "source": "user_supplied_fallback", "retrieval_error": error,
        "model_name": settings.adapter_repo_id.rsplit("/", 1)[-1],
        "repository": settings.adapter_repo_id,
        "repository_url": f"https://huggingface.co/{settings.adapter_repo_id}",
        "base_model_id": "Qwen/Qwen3.5-4B", "architecture": "Qwen3_5ForConditionalGeneration",
        "repository_config": {"model_type": "qwen3_5", "architectures": ["Qwen3_5ForConditionalGeneration"]},
        "adapter_config": {
            "peft_type": "LORA", "task_type": "CAUSAL_LM", "r": 32,
            "lora_alpha": 64, "lora_dropout": 0,
            "base_model_name_or_path": "Qwen/Qwen3.5-4B",
        },
        "claims": OWNER_REPORTED_CLAIMS,
        "claims_note": "Owner-provided figures; repository retrieval failed, so these values are not verified by this runtime.",
        "adapter_files": [], "base_files": [], "model_card": "",
        "checkpoint_bytes": None, "estimated_load_memory_bytes": None,
    }


async def get_metadata(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    try:
        data = await asyncio.to_thread(_fetch, settings)
        settings.model_cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = settings.model_cache_dir / "quantum_intelligence_model_metadata.json"
        cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return data
    except Exception as exc:
        return _fallback(settings, f"{type(exc).__name__}: {exc}")
