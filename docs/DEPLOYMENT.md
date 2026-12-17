# Run my API in Hugging Face Spaces and keep the UI local

I run the FastAPI backend in a Hugging Face Docker Space and leave the Next.js frontend on my computer. My browser talks to the local Next.js proxy; the proxy sends the bearer secret to the Space, so the secret stays on the server.

## 1. Create the Space

I create a **Docker Space** under my Hugging Face account. The Space metadata is in [`backend/README.md`](../backend/README.md), and its image recipe is [`backend/Dockerfile`](../backend/Dockerfile). The service listens on port 7860.

The Next.js server-side API proxy accepts local development origins and exact production origins listed in `FRONTEND_ALLOWED_ORIGINS`. I set that variable to comma-separated HTTPS origins such as `https://my-project.vercel.app`, without paths or wildcards. The proxy rejects other browser origins. The API bearer key remains server-side.

Hugging Face currently lists CPU Basic at 2 vCPU and 16 GB RAM with no hourly compute charge; creating a Docker Space that runs on compute still requires an eligible paid plan. Its listed 1x L4 has 24 GB GPU memory and costs $0.80 per hour. Hardware availability and pricing can change, so I check the Space settings and the [current hardware table](https://huggingface.co/docs/hub/en/spaces-gpus) before selecting anything. CPU hardware can serve metadata, but it is not a practical target for inference with this 4B model.

## 2. Put the backend at the Space root

I clone the new Space repository into a temporary folder outside the project, then copy the backend files to the Space repository root. From the project root, I run these commands in PowerShell and replace the Space name with my own:

```powershell
$spaceRoot = Join-Path $env:TEMP "quantum-intelligence-api-space"
git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME $spaceRoot
Copy-Item .\backend\Dockerfile, .\backend\README.md, .\backend\requirements.txt, .\backend\requirements-model.txt -Destination $spaceRoot -Force
Copy-Item .\backend\app -Destination $spaceRoot -Recurse -Force
Set-Location $spaceRoot
```

I do not copy `.env`, `.venv`, model caches, checkpoints, or training data. The image installs the model dependencies but does not bundle or download weights while building.

From the Space repository folder, I publish the backend files to its `main` branch:

```powershell
git add Dockerfile README.md requirements.txt requirements-model.txt app
git commit -m "Deploy Quantum Intelligence API"
git push
```

I wait until Hugging Face shows the Space as **Running** before starting my local frontend. The official [Docker Spaces guide](https://huggingface.co/docs/hub/en/spaces-sdks-docker) explains the Docker metadata and port settings.

## 3. Add the Space settings

In the Space's **Settings → Variables and secrets**, I add:

| Name | Type | Value |
|---|---|---|
| `APP_ENV` | Variable | `production` |
| `CORS_ORIGINS` | Variable | `["http://localhost:3000","http://127.0.0.1:3000"]` |
| `API_BEARER_TOKEN` | Secret | A new random secret I generate |

The API refuses to start in production without `API_BEARER_TOKEN`. I leave `/health` public for health checks; other routes require the bearer token. The model repository is public, so I do not set `HF_TOKEN` unless Hugging Face later marks the model as gated.

I can generate a 64-character hexadecimal secret in PowerShell:

```powershell
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$apiKey = -join ($bytes | ForEach-Object { $_.ToString('x2') })
$rng.Dispose()
$apiKey
```

I copy the generated value into the Space secret and into my local `.env.local` file in the next step. After saving the Space settings, I wait for it to restart. I open the Space's direct `https://...hf.space` address plus `/health`; I expect `{"status":"ok"}`.

## 4. Point my local frontend at the Space

I create `frontend/.env.local` from `frontend/.env.example`, then set:

```dotenv
NEXT_PUBLIC_API_BASE_URL=/api/backend
BACKEND_API_URL=https://<space-host>.hf.space
BACKEND_API_KEY=<the-same-random-secret>
```

For a production frontend deployment such as Vercel, I set these as server/environment variables in the frontend host and redeploy after changing them. I set `NEXT_PUBLIC_API_BASE_URL=/api/backend` and `FRONTEND_ALLOWED_ORIGINS` to the exact HTTPS origin assigned to the deployed frontend. I can list multiple exact origins separated by commas; I do not use `*`, wildcard subdomains, or origins containing paths. The same-origin frontend calls its Next.js proxy, which then calls the Space. This documents the proxy configuration; it is not a claim that I have deployed or tested the application on Vercel.

I replace `<space-host>` with the exact host shown by Hugging Face. I do not add a `NEXT_PUBLIC_` prefix to `BACKEND_API_KEY`; I keep `.env.local` on my computer and do not commit it.

From the `frontend/` folder I start only the UI:

```powershell
npm install
npm run dev -- --hostname 127.0.0.1
```

I open `http://localhost:3000` and restart Next.js after changing `.env.local`. The model panel should show metadata from the Space. Chat remains unavailable until I explicitly load the model.

## 5. Load the model and manage runtime cost

I choose **Load model weights** only after the Space is running on hardware with enough memory. The first load downloads the base model and adapter, then runs a short inference check. The model is experimental research software, not a clinically validated diagnostic system. The loader reports actual errors and does not substitute another model.

Hugging Face bills upgraded Spaces while their selected hardware is running. I pause or downgrade the Space when I am done. Space disk data is not persistent across restarts unless I attach supported storage, so model files may need to download again after a restart. See the [Space configuration reference](https://huggingface.co/docs/hub/spaces-config-reference) and [GPU hardware and billing details](https://huggingface.co/docs/hub/en/spaces-gpus) for current behavior.

## Troubleshooting

- **The Space fails at startup:** I inspect its build and runtime logs, confirm `APP_ENV=production`, check the `API_BEARER_TOKEN` secret, and verify the Docker metadata in the Space README.
- **`/health` works but model info returns 401:** I check that the Space secret matches `BACKEND_API_KEY` and restart the Space after changing a secret.
- **The frontend says the proxy is not configured:** I check all three entries in `frontend/.env.local`, then restart Next.js.
- **The frontend cannot reach the Space:** I verify the exact `https://...hf.space` host, Space status, and that the API listens on port 7860.
- **Model loading reports insufficient memory:** I select hardware with more available RAM/VRAM. The 170 MB adapter still needs its 4B base model in memory.
- **The Space sleeps or restarts:** I wait for Hugging Face to start it again. The model may need to load again afterward.
