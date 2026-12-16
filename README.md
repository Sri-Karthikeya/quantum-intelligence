# Quantum Intelligence

Quantum Intelligence is an experimental, locally run chat app for quantum-computing questions. The project contains a Next.js interface and a small FastAPI service. The service retrieves public model metadata without fetching weights, and loads the model only after an explicit **Load model** action.

The configured adapter is [`karthikeya1212/adaption_quantum_mutation_diagnosis_q`](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q). The app reads its base model and PEFT configuration from `adapter_config.json`; it does not substitute a different model when an architecture or dependency check fails.

## Project links

- **Hugging Face model repository:** [adaption_quantum_mutation_diagnosis_q](https://huggingface.co/karthikeya1212/adaption_quantum_mutation_diagnosis_q)
- **Kaggle dataset page:** [Adaption Quantum Mutation Diagnosis — Quantum Prompt](https://www.kaggle.com/datasets/pallasrikarthikeya/adaption-quantum-mutation-diagnosis-quantum-prompt?select=kaggle-dataset-cover.png)

The Kaggle link is provided as the dataset page associated with this project. Dataset availability does not by itself establish the adapter's license; see [source terms](research/SOURCES_AND_LICENSES.md) and the model repository's license metadata.

## Verified repository details

The public repository was inspected through Hugging Face's model API and raw files. The adapter snapshot checked was `50c0ab4b2fc0b63cafd8b3106154a44cb2172e82`.

- Base model: `Qwen/Qwen3.5-4B`
- Adapter: PEFT LoRA, `CAUSAL_LM`; rank 32, alpha 64, dropout 0
- Declared architecture: `Qwen3_5ForConditionalGeneration` (`model_type: qwen3_5`), with vision configuration
- Training figures stated by the model card: SFT, 3 epochs, learning rate 0.0003, 86,469 rows from `quantum_mutation_diagnosis & quantum_prompt_templates`
- Training precision stated by the card: BF16 mixed precision; saved adapter weights are FP32
- Adapter file: `adapter_model.safetensors`, 169,907,160 bytes (about 170 MB)
- Hub license metadata: `other`; no separate adapter license is inferred
- The card reports a 33% science win rate. This is a publisher claim, not an independently reproduced or guaranteed result.

These repository and model-card details are not runtime inference verification. The configured model is experimental research software, not a clinically validated diagnostic system.

## Status and checks

- Metadata inspection was verified against the public Hub: the repository card, adapter config, repository config, base config, file list, revision, and metadata-only file sizes were retrieved without fetching model weights.
- On metadata retrieval failure, the API returns the actual error and uses a last-successful metadata cache when present. Without a cache it marks owner-supplied fallback values as unverified.
- On **Load model**, the service checks the installed Transformers multimodal mapping and PEFT task mapping, loads the declared architecture and processor, attaches the adapter, enters evaluation mode, and runs a short real inference check before reporting `ready`.
- No model weights were downloaded, the API was not started, and no inference was run while preparing this repository. The host's installed model libraries, hardware compatibility, and runtime memory use therefore remain unverified.
- Backend validation: 10 tests passed and 1 opt-in test was skipped. The skipped test downloads model weights and runs inference. The tests cover live metadata retrieval, configuration parsing, architecture selection, memory estimates, and failure behavior. See [model inspection and loading](docs/MODEL_INSPECTION_AND_LOADING.md) for runtime limitations.

## Project layout

```text
backend/       Local FastAPI service, Hub inspection, lazy model loading
frontend/      Next.js chat and model information panel
docs/          Local setup, API, model loading, licensing and hosting notes
research/      Data provenance, source terms and evaluation status
scripts/       Local development launchers
```

Prepared datasets, model checkpoints, caches, secrets, and evaluation data are excluded. PQID content remains a quality-improvement candidate, not SFT-approved. Source-specific usage conditions are summarized in [research/source terms](research/SOURCES_AND_LICENSES.md).

## Run locally

Requirements: Python 3.11+, Node.js 20.9+, and npm. The standard launcher installs the small API and UI dependencies; it does not install PyTorch or fetch model weights.

PowerShell:

```powershell
.\scripts\start-local.ps1
```

macOS/Linux:

```bash
bash ./scripts/start-local.sh
```

The UI is served at `http://localhost:3000`; the API is at `http://localhost:8000`. To load the adapter, first install a PyTorch build suitable for your machine, then install `backend/requirements-model.txt`. Open **Model information** and choose **Load model weights**. The service reports file sizes and available runtime memory when it can retrieve them. The base model requires substantially more storage and memory than the adapter file alone.

See [local setup](docs/LOCAL_SETUP.md), [API reference](docs/API.md), and [model inspection and loading](docs/MODEL_INSPECTION_AND_LOADING.md).

To run the API in a protected Hugging Face Docker Space while keeping the UI on your computer, follow [the Space deployment guide](docs/DEPLOYMENT.md). The guide keeps the API key server-side in the local Next.js proxy.

## Licensing

The root Apache-2.0 license covers original application code in this repository only. It does not grant rights to the adapter, base model, or training data. The adapter repository reports license metadata `other`; review its terms before redistribution. Source-specific data conditions are summarized in [research/source terms](research/SOURCES_AND_LICENSES.md).

## GitHub

This directory is a standalone project root and contains no dataset or model artifact. The local Git repository is on `main`, with no commit and no remote configured yet.

Create a **new, empty** GitHub repository (do not initialize it with a README, license, or `.gitignore`), then run these commands in PowerShell from this project directory. Replace `YOUR_USERNAME` and `YOUR_REPOSITORY` with your GitHub account and repository name:

```powershell
git status
git add .
git status
git commit -m "Initial Quantum Intelligence project"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

The second `git status` lets you review what will be committed. If Git reports that `origin` already exists, update it with `git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git`, then run `git push -u origin main`.
