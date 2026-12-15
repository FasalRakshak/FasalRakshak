"""Password-protected, disposable Render demonstration. Run in its own process."""

import base64
import hmac
import os
from pathlib import Path

from starlette.responses import PlainTextResponse

secret_file = Path("/etc/secrets/demo-password")
password = (
    secret_file.read_text().strip()
    if secret_file.is_file()
    else os.environ.get("DEMO_PASSWORD", "")
)
if len(password) < 16:
    raise RuntimeError("Set a private demo password of at least 16 characters")
expected = b"Basic " + base64.b64encode(("demo:" + password).encode())
os.environ["FASAL_DB"] = "sqlite:///data/demo.db"
from backend.main import app, engine, model

if engine.name != "sqlite" or engine.url.database != "data/demo.db":
    raise RuntimeError("Demo requires a separate SQLite database")
model()


@app.middleware("http")
async def protect_demo(request, call_next):
    if request.url.path == "/readyz" and request.method in {"GET", "HEAD"}:
        return PlainTextResponse("ready")
    supplied = request.headers.get("authorization", "").encode()
    if not hmac.compare_digest(supplied, expected):
        return PlainTextResponse(
            "Sign in with the demo credentials.",
            401,
            headers={
                "WWW-Authenticate": 'Basic realm="FasalRakshak demo"',
                "Cache-Control": "no-store",
            },
        )
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Frame-Options"] = "DENY"
    return response
