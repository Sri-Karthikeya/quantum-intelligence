"""Pure parsing and compatibility checks for remote adapter metadata."""
from __future__ import annotations

import json
import re
from typing import Any


def parse_adapter_config(config: dict[str, Any]) -> dict[str, Any]:
    base = config.get("base_model_name_or_path")
    if not isinstance(base, str) or not base.strip():
        raise ValueError("adapter_config.json is missing base_model_name_or_path")
    if str(config.get("peft_type", "")).upper() != "LORA":
        raise ValueError(f"Unsupported PEFT type: {config.get('peft_type')!r}; expected LORA")
    if str(config.get("task_type", "")).upper() != "CAUSAL_LM":
        raise ValueError(f"Unsupported PEFT task: {config.get('task_type')!r}; expected CAUSAL_LM")
    return {
        "base_model_name_or_path": base.strip(),
        "peft_type": config.get("peft_type"),
        "task_type": config.get("task_type"),
        "r": config.get("r"), "lora_alpha": config.get("lora_alpha"),
        "lora_dropout": config.get("lora_dropout"),
        "target_modules": config.get("target_modules"),
        "exclude_modules": config.get("exclude_modules"),
        "modules_to_save": config.get("modules_to_save"),
    }


def select_model_architecture(base_config: dict[str, Any], supported_architectures: set[str]) -> str:
    architectures = base_config.get("architectures") or []
    if isinstance(architectures, str):
        architectures = [architectures]
    for architecture in architectures:
        if architecture in supported_architectures:
            return architecture
    model_type = base_config.get("model_type", "unknown")
    offered = ", ".join(map(str, architectures)) or "none listed"
    raise ValueError(
        f"Installed Transformers has no compatible multimodal auto mapping for "
        f"model_type={model_type!r}, architectures={offered}. Install a Transformers "
        "version that supports this model; no alternate model will be substituted."
    )


def file_entry(file: Any) -> dict[str, Any]:
    size = getattr(file, "size", None)
    lfs = getattr(file, "lfs", None)
    if size is None and lfs is not None:
        size = getattr(lfs, "size", None)
    name = getattr(file, "rfilename", str(file))
    return {"name": name, "size_bytes": size}


def parse_model_card_claims(card: str, files: list[dict[str, Any]]) -> dict[str, Any]:
    """Extract explicitly stated card values; do not infer claims from unrelated text."""
    claims: dict[str, Any] = {}
    section = re.search(r"### AutoScientist Config\s*```json\s*(.*?)\s*```", card, re.S)
    if section:
        try:
            config = json.loads(section.group(1))
            hyper = config.get("hyperparams", {})
            for source, target in (("training_method", "training_method"), ("n_epochs", "training_epochs"),
                                   ("learning_rate", "learning_rate"), ("lora_r", "r"),
                                   ("lora_alpha", "lora_alpha"), ("lora_dropout", "lora_dropout")):
                value = hyper.get(source)
                if value is not None:
                    claims[target] = value
            if config.get("training_type"):
                claims["training_type"] = config["training_type"]
        except (TypeError, json.JSONDecodeError):
            pass
    names = re.search(r"AutoScientist on the\s+(.+?)\s+dataset", card, re.I)
    if names:
        claims["training_dataset_names"] = names.group(1).strip().strip("`")
    rows = re.search(r"trained on\s+([\d,]+)\s+rows", card, re.I)
    if rows:
        claims["training_dataset_rows"] = int(rows.group(1).replace(",", ""))
    precision = re.search(
        r"saved directly\s+from those master weights as\s+(?:full[- ]precision\s+)?([A-Z0-9]+)",
        card, re.I,
    )
    if precision:
        claims["adapter_precision"] = precision.group(1).upper()
    training_precision = re.search(
        r"(?:trained\s+in|trained\s+using|training\s+used|training\s+was\s+(?:performed|done)\s+in)"
        r"\s+([A-Z0-9]+)\s+mixed precision",
        card, re.I,
    )
    if training_precision:
        claims["training_precision"] = training_precision.group(1).upper()
    weight = next((item for item in files if "adapter_model" in item["name"]
                   and item["name"].endswith(".safetensors")), None)
    if weight:
        claims["adapter_file"] = weight["name"]
        if weight.get("size_bytes") is not None:
            claims["adapter_size_bytes"] = weight["size_bytes"]
    win = re.search(r"\|\s*science\s*\|\s*(\d+(?:\.\d+)?%)\s*\|", card, re.I)
    if win:
        claims["science_win_rate"] = win.group(1)
    return claims
