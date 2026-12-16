# Hugging Face Space API with a local frontend

This setup runs the FastAPI service in a Docker Space and keeps the Next.js UI on your computer. It does not deploy the frontend. The Space API requires a bearer secret; the local Next.js server forwards requests so the secret is not included in browser JavaScript.

## 1. Create the Space

Create a **Docker** Space under your Hugging Face account. The Docker Space config is in `backend/README.md`, and its image recipe is `backend/Dockerfile`. A Docker Space runs on the default CPU hardware unless you choose an upgrade. CPU hardware can serve metadata, but practical inference for this 4B model should use a GPU with enough memory. Current Hugging Face hardware documentation lists L4 x1 at 24 GB VRAM and $0.80/hour; check the Space Settings for current availability and charges before selecting hardware. Docker compute Spaces also require an eligible paid plan, even when using CPU Basic.

## 2. Put the backend files at the Space repository root

Clone the new Space repository into a temporary folder outside this project. Copy these items from this project's `backend/` into the Space repository root:

- `Dockerfile`
- `README.md`
- `requirements.txt`
- `requirements-model.txt`
- `app/`

For example, from the project root in PowerShell:

```powershell
$spaceRoot = Join-Path $env:TEMP "quantum-intelligence-api-space"
git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME $spaceRoot
Copy-Item .\backend\Dockerfile, .\backend\README.md, .\backend\requirements.txt, .\backend\requirements-model.txt -Destination $spaceRoot -Force
Copy-Item .\backend\app -Destination $spaceRoot -Recurse -Force
Set-Location $spaceRoot
```

Do not copy `.env`, `model_cache/`, `.venv/`, or any model checkpoints. The Docker image installs the model dependencies, but it does not bundle or download weights during build.

From the Space repository folder, push those files to the Space's `main` branch:

```powershell
git add Dockerfile README.md requirements.txt requirements-model.txt app
git commit -m "Deploy Quantum Intelligence API"
git push
```

Hugging Face builds the Docker image. Wait until the Space shows **Running** before starting the frontend.

## 3. Configure Space variables and secret

In the Space's **Settings → Variables and secrets**, add:

| Name | Type | Value |
|---|---|---|
| `APP_ENV` | Variable | `production` |
| `CORS_ORIGINS` | Variable | `["http://localhost:3000","http://127.0.0.1:3000"]` |
| `API_BEARER_TOKEN` | Secret | A new random secret you generate |

The API refuses to start in production without `API_BEARER_TOKEN`. Keep the Space's `/health` endpoint public for health checks; all other API routes require the secret. Do not set `HF_TOKEN` for the public model repositories. If Hub later reports that a model is gated, add a read-only token as a Space secret named `HF_TOKEN`.

Generate a 64-character key in PowerShell, then copy the printed value into the Space secret and the local `.env.local` file below:

```powershell
$apiKey = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$apiKey
```

After saving variables/secrets, wait for the Space to restart. The Space's direct host is shown on its page; it has an `https://...hf.space` URL. Check `https://<space-host>/health` and expect `{"status":"ok"}`.

## 4. Point your local frontend at the Space

Create `frontend/.env.local` from `frontend/.env.example`, then set:

```dotenv
NEXT_PUBLIC_API_BASE_URL=/api/backend
BACKEND_API_URL=https://<space-host>.hf.space
BACKEND_API_KEY=<the-same-random-secret>
```

Use the exact direct host shown by Hugging Face. `BACKEND_API_KEY` must not have a `NEXT_PUBLIC_` prefix. Keep `.env.local` on your computer and never commit it.

Run only the frontend, from `frontend/`:

```powershell
npm install
npm run dev -- --hostname 127.0.0.1
```

Open `http://localhost:3000`. Restart Next.js after changing `.env.local`. The model information panel should show live metadata from the Space; chat stays unavailable until the model is explicitly loaded.

## 5. Load the model and manage cost

Choose **Load model weights** only after the Space is running on suitable hardware. The first load downloads the base model and adapter, then runs an inference check. This adapter is experimental research software, not a clinically validated diagnostic system. A CPU Space may start the API but is not a practical inference target for this model.

GPU Spaces are billed by their selected hardware while running; pause or downgrade the Space when you are finished. Space disk data is not persistent across restarts unless you attach supported storage, so model files may need to download again after a restart. The loader reports actual failures; it does not substitute another model.

## Troubleshooting

- **Space fails at startup:** inspect Space build/runtime logs. Check `APP_ENV=production`, the `API_BEARER_TOKEN` secret, and the Docker SDK metadata in `README.md`.
- **`/health` works but model info says 401:** the Space secret and local `BACKEND_API_KEY` differ, or the Space has not restarted after changing the secret.
- **Frontend reports proxy not configured:** verify all three entries in `frontend/.env.local`, then restart Next.js.
- **Frontend reports it cannot reach the Space:** confirm the exact `https://...hf.space` host, Space status, and that its API is listening on port 7860.
- **Model loading reports insufficient memory:** select hardware with more GPU/RAM memory. The saved 170 MB adapter still needs its 4B base model in memory.
- **Space sleeps or restarts:** the frontend will show an API error until Hugging Face starts the Space again. The model may need to reload afterward.

For current Docker metadata, Space secrets, and hardware details, see the official [Docker Spaces guide](https://huggingface.co/docs/hub/spaces-sdks-docker), [configuration reference](https://huggingface.co/docs/hub/spaces-config-reference), and [GPU hardware page](https://huggingface.co/docs/hub/spaces-gpus).
