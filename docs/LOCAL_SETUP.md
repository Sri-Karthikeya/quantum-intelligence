# Local setup

The API and UI can start without PyTorch or model weights. Model metadata inspection uses the Hugging Face Hub API and caches only the model card, JSON configs, and repository metadata in `backend/model_cache/` (or `MODEL_CACHE_DIR`). Model weights are first requested only after a user presses **Load model weights**.

## Requirements

- Python 3.11 or newer
- Node.js 20.9 or newer and npm
- Internet access for first-time app dependency installation and live Hugging Face metadata
- Additional RAM, accelerator memory, disk space, and a platform-matched PyTorch installation to load the base model and adapter

## One-command local run

From the project root:

```powershell
.\scripts\start-local.ps1
```

```bash
bash ./scripts/start-local.sh
```

This creates a Python virtual environment, installs only `backend/requirements.txt`, installs frontend packages, starts the API on loopback port 8000, and runs the UI on loopback port 3000. It does not install PyTorch, download model weights, or expose the service on a public interface. Stop the UI with Ctrl+C; the launcher stops its API process.

## Install model-loading packages

First select a PyTorch wheel that matches the operating system and CUDA/CPU/Apple setup. Then, from the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-model.txt
```

```bash
.venv/bin/python -m pip install -r backend/requirements-model.txt
```

The file includes Transformers, PEFT, Accelerate, Pillow, and torchvision. PyTorch builds and accelerator wheels are platform-specific; follow the official [PyTorch install selector](https://pytorch.org/get-started/locally/). The model loader refuses non-safetensors adapter weights and does not quantize or silently replace the model.

After installation, start the app and choose **Load model weights** in the UI. The loader checks repository configs, installed Transformers architecture mappings, memory estimates, processor/tokenizer behavior, PEFT attachment, and a short inference prompt. `ready` is reported only after the inference check succeeds.

## Configuration

Copy `backend/.env.example` to `backend/.env` only if you need custom values. The app defaults to the supplied public repository. Leave `HF_BASE_MODEL` blank: the loader reads `base_model_name_or_path` from `adapter_config.json`. `HF_TOKEN` is only for private or gated repositories; never put it in the frontend or commit a populated `.env`.

Frontend API address can be changed by copying `frontend/.env.example` to `frontend/.env.local` and setting `NEXT_PUBLIC_API_BASE_URL`. The development API has no authentication and should stay on loopback. For a remote production API, use the protected proxy setup in [deployment](DEPLOYMENT.md); production requires an API bearer secret.

## Troubleshooting

- **Hub metadata cannot be fetched:** the model panel displays the actual error and uses the last successful local metadata cache if one exists. The app does not claim that a connector or network error means the Hub repository is gone.
- **Architecture mapping missing:** install a Transformers release whose `AutoModelForMultimodalLM` mapping supports the base model's architecture; then retry. The loader never substitutes a causal-only model class.
- **Processor or PEFT failure:** read the displayed traceback summary; processor parsing and a small generation check must succeed before the model becomes ready.
- **Insufficient memory:** inspect the repository checkpoint-size estimate and the runtime memory panel. The estimate is approximate. Free RAM/VRAM or use more capable hardware; loading an adapter does not remove the base model's memory requirement.
- **Cancel model load:** cancellation is checked between load phases. A Hub download or Transformers `from_pretrained` operation already in progress may finish before cancellation takes effect.
