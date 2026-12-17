# How I inspect and load the model

I use the public [Quantum Intelligence adapter repository](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q). I inspected its model card, adapter configuration, repository config, base config, file list, and revision at adapter commit [`50c0ab4b2fc0b63cafd8b3106154a44cb2172e82`](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q/tree/50c0ab4b2fc0b63cafd8b3106154a44cb2172e82). I could not refresh the Hugging Face page through the available live route on 2026-12-17, so I distinguish that recorded snapshot from current live metadata.

## What I read from the inspected snapshot

| Evidence | Value |
|---|---|
| `adapter_config.json` | Base model `Qwen/Qwen3.5-4B`; PEFT type `LORA`; task `CAUSAL_LM`; rank 32; alpha 64; dropout 0 |
| Adapter repository `config.json` | `model_type: qwen3_5`; architecture `Qwen3_5ForConditionalGeneration` |
| Base model config | `Qwen3_5ForConditionalGeneration`, with vision configuration and a video token ID |
| Processor and tokenizer | Files are published by the base repository |
| Adapter weights | `adapter_model.safetensors`, 169,907,160 bytes; the card states FP32 saved weights and BF16 mixed-precision training |
| Training details on the card | SFT, 3 epochs, learning rate 0.0003, 86,469 rows, dataset labels `quantum_mutation_diagnosis` and `quantum_prompt_templates` |
| Model-card evaluation claim | 33% science win rate; this is the owner's comparative metric, not an accuracy score |
| Hub license metadata | `other`; I do not infer a separate adapter license from this field |

I treat training and evaluation details as claims published by the model owner. The card and adapter configuration are evidence of what the repository stated at the inspected revision; they do not prove that I reproduced the training or evaluation.

## Metadata without downloading weights

When I open model information in the app, the service retrieves the model card, adapter configuration, model configuration, base-model configuration, file list, revision IDs, and metadata-only file sizes. It does not fetch the adapter or base-model weights for this screen. If the request fails, the UI shows the actual error and uses a last successful metadata cache if one exists. Without a cache, owner-provided fallback values are marked unverified.

## What happens when I choose **Load model**

The service starts loading only after the explicit load request. It follows this sequence:

1. Read `base_model_name_or_path` from `adapter_config.json`; reject a missing or conflicting base-model ID.
2. Read adapter and base repository configs at their inspected revisions; reject conflicting model types or architectures.
3. Confirm that the adapter repository contains `adapter_model.safetensors` and that the installed PEFT version exposes the `CAUSAL_LM` wrapper.
4. Load the base `AutoConfig` without its weights. Check the installed Transformers `AutoModelForMultimodalLM` mapping for the declared architecture.
5. Compare available host and accelerator memory with an approximate estimate based on the checkpoint sizes.
6. Load the mapped multimodal base architecture, its `AutoProcessor` and tokenizer, attach the adapter with PEFT, and switch the model to evaluation mode.
7. Run a short text-generation check. The API reports `ready` only if it gets non-empty output.

I use `AutoModelForMultimodalLM`, not `AutoModelForCausalLM`, because the repository config declares `Qwen3_5ForConditionalGeneration`. The [Transformers Qwen3.5 guide](https://huggingface.co/docs/transformers/main/model_doc/qwen3_5) distinguishes the text-only `Qwen3_5ForCausalLM` from the conditional-generation architecture used with a processor. At runtime I check the installed mapping instead of assuming that every Transformers version supports it. For the adapter attachment, I follow the PEFT [model API](https://huggingface.co/docs/peft/main/package_reference/peft_model) and check the installed PEFT mapping before loading weights.

## What I have and have not verified at runtime

I did not install PyTorch, Transformers, or PEFT, download either checkpoint, start the API, or run model inference while preparing this public repository. I therefore do not claim that a particular runtime version combination, processor, adapter attachment, or hardware setup has loaded successfully on my machine. The app reports the actual device, available memory, library versions, and loaded files only after a successful load.

The memory figure is an estimate based on published checkpoint sizes, not a hardware guarantee. The loader surfaces network, architecture, PEFT, processor, and insufficient-memory errors; it does not substitute another model. Cancellation is checked between phases. A download or framework load already in progress may finish before cancellation takes effect.

The repository name contains “diagnosis,” but that does not establish clinical validity. I describe this as experimental research software, not as a validated medical diagnostic system. My published-result and independent-evaluation limits are in [my evaluation record](../research/EVALUATION.md).
