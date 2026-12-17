# Run Quantum Intelligence locally

I start the frontend and API on my computer. The app can show model metadata without PyTorch or model weights. It requests weights only after I choose **Load model weights**.

## What I need

- Python 3.11 (the launch scripts explicitly select Python 3.11)
- Node.js 20.9 or newer and npm
- Internet access to install dependencies and retrieve public Hugging Face metadata
- For model inference: a compatible PyTorch build, disk space, RAM, and accelerator memory for the base model and adapter

## Start the app

From the project root, I run:

```powershell
.\scripts\start-local.ps1
```

On macOS or Linux, I run:

```bash
bash ./scripts/start-local.sh
```

The launcher creates a local Python virtual environment, installs `backend/requirements.txt` and the frontend packages, starts the API on `127.0.0.1:8000`, and starts the UI on `127.0.0.1:3000`. It does not install PyTorch or fetch model weights. I stop the UI with Ctrl+C; the launcher also stops its API process.

I open `http://localhost:3000` in my browser. The API listens at `http://localhost:8000`.

## Install packages for model loading

I first select a PyTorch build that matches my operating system and CPU/GPU setup. From the project root, I install the model dependencies into the local environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-model.txt
```

```bash
.venv/bin/python -m pip install -r backend/requirements-model.txt
```

The requirements file includes Transformers, PEFT, Accelerate, Pillow, and torchvision. I choose the matching PyTorch package from the official [PyTorch install selector](https://pytorch.org/get-started/locally/). The loader requires safetensors and does not quantize or substitute another model.

After installation, I start the app and choose **Load model weights** in the UI. The API reads the repository configuration, checks the installed Transformers architecture mapping and available memory, loads the processor and tokenizer, attaches the adapter, and runs a short generation check. It reports `ready` only when that check succeeds. This is a runtime smoke check, not a quality benchmark.

## Configuration

I copy `backend/.env.example` to `backend/.env` only if I need custom API values. The app uses the public adapter by default. I leave `HF_BASE_MODEL` blank so the loader reads `base_model_name_or_path` from `adapter_config.json`. I use `HF_TOKEN` only for a private or gated repository; I never put it in frontend variables or commit it.

If I need to change the frontend API address, I copy `frontend/.env.example` to `frontend/.env.local` and set `NEXT_PUBLIC_API_BASE_URL`. The local API has no authentication, so I keep it on loopback. For a remote API, I use the protected server-side proxy described in [deployment](DEPLOYMENT.md); production requires an API bearer secret.

## Troubleshooting

- **Hugging Face metadata cannot be fetched:** I check the network and read the actual error in the model panel. If a successful cache exists, the app can show it; a connection error does not mean the model repository is gone.
- **Transformers does not support the architecture:** I install a release whose `AutoModelForMultimodalLM` mapping includes the declared architecture, then try again. The loader does not fall back to a causal-only class.
- **Processor or PEFT setup fails:** I read the displayed error. The processor, adapter attachment, and short generation check must succeed before the API reports `ready`.
- **Memory is insufficient:** I compare the runtime memory display with the approximate checkpoint estimate and free RAM/VRAM or select larger hardware. The adapter still needs the 4B base model in memory.
- **I cancel a load:** cancellation is checked between load phases. An active Hugging Face download or `from_pretrained` operation may finish before cancellation takes effect.

For request paths and authentication, I use the [API reference](API.md). For the model configuration and loader sequence, I use [model inspection and loading](MODEL_INSPECTION_AND_LOADING.md).
