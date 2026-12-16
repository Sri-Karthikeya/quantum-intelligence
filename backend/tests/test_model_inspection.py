"""Offline unit tests plus explicitly gated live-Hub/model integration checks."""
from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import sys
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.model.inspection import parse_adapter_config, parse_model_card_claims, select_model_architecture
from app.model.memory import InsufficientMemoryError, check_memory_capacity, estimate_checkpoint_bytes


class InspectionTests(unittest.TestCase):
    def test_adapter_configuration_is_read_without_defaults(self) -> None:
        config = {"base_model_name_or_path": "Qwen/Qwen3.5-4B", "peft_type": "LORA",
                  "task_type": "CAUSAL_LM", "r": 32, "lora_alpha": 64, "lora_dropout": 0.0,
                  "target_modules": ["q_proj"]}
        parsed = parse_adapter_config(config)
        self.assertEqual(parsed["base_model_name_or_path"], "Qwen/Qwen3.5-4B")
        self.assertEqual(parsed["r"], 32)
        self.assertEqual(parsed["target_modules"], ["q_proj"])
        self.assertIsNone(parsed["modules_to_save"])

    def test_wrong_peft_type_and_missing_base_fail(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported PEFT type"):
            parse_adapter_config({"base_model_name_or_path": "a/b", "peft_type": "IA3", "task_type": "CAUSAL_LM"})
        with self.assertRaisesRegex(ValueError, "base_model_name_or_path"):
            parse_adapter_config({"peft_type": "LORA", "task_type": "CAUSAL_LM"})

    def test_architecture_is_selected_from_supported_runtime_mapping(self) -> None:
        config = {"model_type": "qwen3_5", "architectures": ["Qwen3_5ForConditionalGeneration"]}
        self.assertEqual(select_model_architecture(config, {"Qwen3_5ForConditionalGeneration"}),
                         "Qwen3_5ForConditionalGeneration")
        with self.assertRaisesRegex(ValueError, "no compatible multimodal auto mapping"):
            select_model_architecture(config, {"OtherModelForConditionalGeneration"})

    def test_publisher_claims_are_parsed_from_card_without_inference(self) -> None:
        card = """Trained with AutoScientist on the `quantum_mutation_diagnosis & quantum_prompt_templates` dataset.
        The model was trained on 86,469 rows. Training used BF16 mixed precision. The adapter was saved directly
        from those master weights as full-precision FP32.

        ### AutoScientist Config
        ```json
        {"hyperparams":{"training_method":"SFT","n_epochs":3,"learning_rate":0.0003,
        "lora_r":32,"lora_alpha":64,"lora_dropout":0.0}}
        ```

        | science | 33% |
        """
        claims = parse_model_card_claims(card, [
            {"name": "adapter_model.safetensors", "size_bytes": 169_907_160},
        ])
        self.assertEqual(claims["training_method"], "SFT")
        self.assertEqual(claims["training_epochs"], 3)
        self.assertEqual(claims["learning_rate"], 0.0003)
        self.assertEqual(claims["training_dataset_rows"], 86469)
        self.assertEqual(claims["training_dataset_names"], "quantum_mutation_diagnosis & quantum_prompt_templates")
        self.assertEqual(claims["training_precision"], "BF16")
        self.assertEqual(claims["adapter_precision"], "FP32")
        self.assertEqual(claims["adapter_size_bytes"], 169_907_160)
        self.assertEqual(claims["science_win_rate"], "33%")

    def test_safetensors_file_sizes_are_summed(self) -> None:
        files = [SimpleNamespace(rfilename="adapter_model.safetensors", size=170),
                 SimpleNamespace(rfilename="README.md", size=11),
                 SimpleNamespace(rfilename="model-00001.safetensors", size=None,
                                 lfs=SimpleNamespace(size=300))]
        self.assertEqual(estimate_checkpoint_bytes(files), 470)
        self.assertEqual(estimate_checkpoint_bytes([
            {"name": "adapter_model.safetensors", "size_bytes": 170},
            {"name": "README.md", "size_bytes": 11},
            {"name": "model.safetensors", "size_bytes": None},
        ]), 170)

    def test_memory_estimate_rejects_insufficient_capacity_before_loading(self) -> None:
        with self.assertRaisesRegex(InsufficientMemoryError, "Insufficient available memory"):
            check_memory_capacity(1_000, 500, 200)
        required, capacity = check_memory_capacity(1_000, 1_000, 1_000)
        self.assertEqual(required, 1_300)
        self.assertEqual(capacity, 2_000)


class OptionalRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("pydantic_settings"), "install backend requirements")
    def test_metadata_failure_surfaces_error_and_uses_last_good_cache(self) -> None:
        from app.core.config import Settings
        from app.model import metadata
        with TemporaryDirectory() as directory:
            settings = Settings(model_cache_dir=Path(directory))
            cache = {"source": "live", "repository": "owner/model", "base_model_id": "org/base"}
            (Path(directory) / "quantum_intelligence_model_metadata.json").write_text(json.dumps(cache), encoding="utf-8")
            with patch.object(metadata, "_fetch", side_effect=OSError("test network failure")):
                result = asyncio.run(metadata.get_metadata(settings))
            self.assertEqual(result["source"], "cache")
            self.assertIn("test network failure", result["retrieval_error"])

    @unittest.skipUnless(importlib.util.find_spec("pydantic_settings"), "install backend requirements")
    def test_load_failure_is_retained_in_status(self) -> None:
        from app.core.config import Settings
        from app.core.errors import ModelLoadError
        from app.model import manager
        instance = manager.ModelManager()
        with TemporaryDirectory() as directory, patch.object(manager, "load_adapter", side_effect=RuntimeError("base config load failed")):
            with self.assertRaisesRegex(ModelLoadError, "base config load failed"):
                asyncio.run(instance.load(Settings(model_cache_dir=Path(directory))))
        self.assertEqual(instance.status()["status"], "failed")
        self.assertIn("base config load failed", instance.status()["error"])

    @unittest.skipUnless(importlib.util.find_spec("pydantic_settings"), "install backend requirements")
    def test_load_cancel_request_is_reported(self) -> None:
        from app.model.manager import ModelManager
        instance = ModelManager()
        instance._state = "loading"
        instance._load_cancel = threading.Event()
        self.assertTrue(instance.cancel_load())
        self.assertTrue(instance._load_cancel.is_set())


@unittest.skipUnless(os.getenv("QI_LIVE_HUB_TESTS") == "1", "set QI_LIVE_HUB_TESTS=1 to query public Hub metadata")
class LiveHubTests(unittest.TestCase):
    def test_public_repository_metadata_and_configs_are_retrievable(self) -> None:
        from app.core.config import Settings
        from app.model.metadata import _fetch
        result = _fetch(Settings())
        self.assertTrue(result["revision"])
        self.assertEqual(result["adapter_config"]["base_model_name_or_path"], "Qwen/Qwen3.5-4B")
        self.assertTrue(result["adapter_files"])


@unittest.skipUnless(os.getenv("QI_RUN_MODEL_INTEGRATION") == "1", "explicit opt-in downloads model weights and runs local inference")
class ModelIntegrationTests(unittest.TestCase):
    def test_processor_adapter_load_and_short_inference(self) -> None:
        from app.core.config import Settings
        from app.model.loader import load_adapter
        result = load_adapter(Settings(), threading.Event())
        self.assertEqual(result["inference_test"]["status"], "passed")
        self.assertTrue(result["inference_test"]["output"])
        self.assertIn("Qwen3_5ForConditionalGeneration", result["architecture"])


if __name__ == "__main__":
    unittest.main()
