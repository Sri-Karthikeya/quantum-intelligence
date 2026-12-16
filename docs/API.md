# Local API

The development API binds to loopback by default through the launch scripts and does not require a key. In production, `API_BEARER_TOKEN` is required and all routes except `/health` require `Authorization: Bearer <token>`. Keep the token on the server; the recommended local frontend setup uses the Next.js proxy and does not expose it to browser code.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness check; does not load a model |
| GET | `/v1/status` | Current load state, error, resolved model/runtime details |
| GET | `/v1/model/info` | Hub card/config/revision/file metadata; does not fetch weights |
| GET | `/v1/models` | Configured adapter ID |
| GET | `/v1/system` | Python and available Torch/accelerator information |
| POST | `/v1/model/load` | Explicitly fetch and load base model and adapter, then run smoke inference |
| POST | `/v1/model/cancel` | Request cancellation at the next model-load phase boundary |
| POST | `/v1/chat/completions` | OpenAI-style local chat; supports server-sent event streaming |
| POST | `/v1/chat/stop` | Stop generation for a specified request ID |

Example chat payload:

```json
{
  "messages": [{"role": "user", "content": "Explain a Bell state."}],
  "stream": true,
  "temperature": 0.7,
  "top_p": 0.9,
  "max_tokens": 512,
  "request_id": "a-client-generated-uuid"
}
```

The model endpoint returns HTTP 409 before a successful load. A failed metadata inspection is included in `/v1/model/info` as a retrieval error and can use the last successful metadata cache. Load errors include the actual failure summary and leave status `failed` for inspection.
