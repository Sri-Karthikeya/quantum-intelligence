---
title: Quantum Intelligence API
emoji: ⚛️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
---

# Quantum Intelligence API

I run the FastAPI service in this Docker Space on port 7860. In Space settings I set `APP_ENV=production` and add `API_BEARER_TOKEN` as a secret. `/health` stays public for health checks; every other route requires the bearer token.

The Docker image installs the model-loading dependencies. It does not bundle or download model weights at build time. The base model and adapter are fetched only after an authenticated `POST /v1/model/load`. For practical inference, I need a GPU Space with enough memory for the 4B base model as well as the adapter.
