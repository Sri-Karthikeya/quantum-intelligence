---
title: Quantum Intelligence API
emoji: ⚛️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
---

# Quantum Intelligence API Space

This folder is the root of the Docker Space repository. It serves the FastAPI API on port 7860. Set `APP_ENV=production` and add `API_BEARER_TOKEN` as a Space secret before starting it. The `/health` endpoint is public for health checks; all other routes require the bearer token.

The Docker image installs the project's model-loading dependencies. Loading the 4B base model and adapter happens only after an authenticated `POST /v1/model/load`. A GPU Space with sufficient memory is needed for practical inference. No model weights are bundled in this repository.
