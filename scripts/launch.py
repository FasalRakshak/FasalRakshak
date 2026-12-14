import os
import secrets
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn


def launch():
    if (
        not Path("frontend/dist/index.html").exists()
        or not Path("ml/models/crop.joblib").exists()
    ):
        raise SystemExit("Run setup.bat first")
    key = Path("data/admin.key")
    key.parent.mkdir(exist_ok=True)
    if not key.exists() and not os.environ.get("FASAL_ADMIN"):
        key.write_text(secrets.token_urlsafe(32))
    from backend.main import app, model

    model()
    url = "http://127.0.0.1:8000"

    def open_browser():
        for _ in range(60):
            try:
                with urllib.request.urlopen(url + "/api/health", timeout=1) as r:
                    if r.status == 200:
                        webbrowser.open(url)
                        return
            except OSError:
                time.sleep(0.3)

    if not os.getenv("FASAL_NO_BROWSER"):
        threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    launch()
