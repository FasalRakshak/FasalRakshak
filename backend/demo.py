"""Hosted entry point. The demo password unlocks only the shared farms."""

import os

from starlette.responses import PlainTextResponse

os.environ["FASAL_HOSTED"] = "1"
from backend.main import accounts, app, model

if accounts is None:
    raise RuntimeError("Live site requires its own PostgreSQL workspace")
model()


@app.middleware("http")
async def protect_response(request, call_next):
    if request.url.path == "/readyz" and request.method in {"GET", "HEAD"}:
        return PlainTextResponse("ready")
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
        "object-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        f"connect-src 'self' {accounts.url}/ https://api.open-meteo.com"
    )
    return response
