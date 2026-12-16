"""FastAPI application. Importing this module never loads model weights."""
import hmac

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", description="Local quantum-focused chat API")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                   allow_credentials=True, allow_methods=["GET", "POST"],
                   allow_headers=["Authorization", "Content-Type"])
app.include_router(router)


@app.middleware("http")
async def protect_api(request: Request, call_next):
    """Require a bearer key for API routes in production; keep Space health checks public."""
    if request.url.path == "/health" or request.method == "OPTIONS":
        return await call_next(request)
    expected = settings.api_bearer_token
    if expected is not None:
        supplied = request.headers.get("authorization", "")
        expected_header = f"Bearer {expected.get_secret_value()}"
        if not hmac.compare_digest(supplied, expected_header):
            return JSONResponse(status_code=401, content={"detail": "Missing or invalid API bearer token"})
    return await call_next(request)
