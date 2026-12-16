# Model inspection and loading

## Repository inspection

The public adapter repository is [`karthikeya1212/adaption_quantum_mutation_diagnosis_q`](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q). The metadata/API and repository files were retrieved successfully at adapter commit `50c0ab4b2fc0b63cafd8b3106154a44cb2172e82`. An earlier browser/network route returned connection errors; those errors did not mean the repository was unavailable. Inspection later succeeded through Hugging Face's public model API and raw repository files.

Values read from the repository snapshot:

- `adapter_config.json`: base `Qwen/Qwen3.5-4B`; `peft_type=LORA`; `task_type=CAUSAL_LM`; `r=32`; `lora_alpha=64`; `lora_dropout=0`; seven target modules; 251 excluded module paths, all under visual modules.
- Adapter repository `config.json`: `model_type=qwen3_5`; architecture `Qwen3_5ForConditionalGeneration`.
- Base config: architecture `Qwen3_5ForConditionalGeneration`, with vision configuration and a video token ID. The base repository also publishes processor and tokenizer files.
- Adapter weight: `adapter_model.safetensors`, 169,907,160 bytes. The model card states the saved adapter is FP32 and the training used BF16 mixed precision. The adapter is not described as quantized.
- Model card claims: SFT, 3 epochs, learning rate 0.0003, and 86,469 rows from `quantum_mutation_diagnosis & quantum_prompt_templates`.
- Hub license metadata: `other`. The project does not treat that metadata as an independent Apache, MIT, or other license grant.
- Model card evaluation claim: 33% science win rate. The task set, sample count, judging procedure, baseline, and independent reproduction were not established here; this value is not guaranteed performance.

The app fetches the current card, configuration JSON, file listing, and commit IDs dynamically. If retrieval fails, it displays the actual error and uses a last-successful metadata cache if available; otherwise, any owner-provided fallback is explicitly labeled unverified. Metadata inspection uses small text/JSON files and metadata-only file-size requests. It does not fetch weights.

## Runtime loader checks

Model weights are fetched only by the explicit `POST /v1/model/load` action, which is connected to the existing **Load model** buttons.

1. Read the adapter config and obtain `base_model_name_or_path`; reject missing or conflicting base IDs.
2. Read the adapter and base repository configs at pinned revisions; fail if their declared model types or architectures conflict.
3. Confirm the safetensors adapter file is listed and the installed PEFT runtime exposes its `CAUSAL_LM` wrapper mapping.
4. Load the base `AutoConfig` without loading its weights. Inspect the installed Transformers `AutoModelForMultimodalLM` mapping for that config and require it to include the declared `Qwen3_5ForConditionalGeneration` architecture with text generation support.
5. Check available host/accelerator memory against an approximate checkpoint-based estimate when file sizes are available.
6. Load the mapped full multimodal architecture, then its `AutoProcessor` and tokenizer, attach the adapter with PEFT, and set evaluation mode.
7. Run a short real text generation check. The API reports `ready` only if that check returns non-empty output.

The loading path uses `AutoModelForMultimodalLM`, not `AutoModelForCausalLM`. The current [Qwen3.5 Transformers guide](https://huggingface.co/docs/transformers/main/model_doc/qwen3_5) distinguishes the text-only `Qwen3_5ForCausalLM` from the full `Qwen3_5ForConditionalGeneration` architecture used with a processor for multimodal inputs. The installed Transformers mapping is checked at runtime against the retrieved config. The [PEFT model API](https://huggingface.co/docs/peft/main/package_reference/peft_model) documents loading an adapter onto an already initialized base model; this project checks the installed PEFT mapping before the actual adapter attachment.

## What remains runtime-dependent

This project build did not install PyTorch, Transformers, or PEFT, download either model checkpoint, start the API, or run inference. Therefore these are **not** claimed as verified here: the installed runtime version combination on the user's machine, processor compatibility in that environment, adapter attachment against downloaded weights, RAM/VRAM needs, and inference success. The loader surfaces incompatibility, network, and insufficient-memory errors rather than substituting another model. Cancellation is cooperative: an active Hub download or framework load step may finish before cancellation is observed.

The checkpoint-based memory value is a rough estimate, not a complete hardware recommendation. Runtime status reports actual device, library versions, observed memory, and loaded files only after a successful load.

## Safety and evaluation

The repository name includes “diagnosis” but that is not evidence of clinical validity. This is an experimental research model, not a validated medical diagnostic system. The reported 33% science win rate is a model-card claim, not a medical accuracy score or a guaranteed outcome.
