import hashlib
import json
import os
import secrets
import socket
import threading
import time
import webbrowser
from http.client import HTTPConnection, HTTPException
from pathlib import Path

import uvicorn

from backend.database import database_identity

HOST = "127.0.0.1"


def instance_id():
    # Vite's index references hashed assets. Distinguish builds and extracted folders.
    index = Path("frontend/dist/index.html").resolve()
    return hashlib.sha256(
        bytes(index) + b"\0" + index.read_bytes() + database_identity()
    ).hexdigest()


def running(port):
    conn = HTTPConnection(HOST, port, timeout=1)
    try:

        def read(path):
            conn.request("GET", path)
            response = conn.getresponse()
            if response.status != 200 or response.getheader(
                "X-Fasal-Instance"
            ) != instance_id():
                return None
            return json.loads(response.read(1024 * 1024))

        health = read("/api/health")
        return (
            isinstance(health, dict)
            and health.get("status") == "ok"
            and health.get("model") is True
            and read("/openapi.json")["info"]["title"] == "FasalRakshak"
        )
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        return False
    finally:
        conn.close()


def show(port):
    url = f"http://{HOST}:{port}/"
    print(f"Open {url}", flush=True)
    if not os.getenv("FASAL_NO_BROWSER"):
        webbrowser.open(url)


def launch():
    if (
        not Path("frontend/dist/index.html").exists()
        or not Path("ml/models/crop.joblib").exists()
    ):
        raise SystemExit("Run setup.bat first")

    # Reserve the port before loading the model so another launch cannot take it.
    with socket.socket() as listener:
        for port in range(8000, 8010):
            try:
                listener.bind((HOST, port))
                break
            except OSError as exc:
                if exc.errno not in (98, 48, 10048, 10013):
                    raise
                if running(port):
                    print(
                        "FasalRakshak is already running. Reusing the existing server."
                    )
                    show(port)
                    return
                print(f"Port {port} is busy. Trying the next local port.")
        else:
            raise SystemExit("No free local port in 8000-8009.")

        key = Path("data/admin.key")
        key.parent.mkdir(exist_ok=True)
        if not key.exists() and not os.environ.get("FASAL_ADMIN"):
            key.write_text(secrets.token_urlsafe(32))
        from backend.main import app, model

        model()
        server = uvicorn.Server(
            uvicorn.Config(
                app, host=HOST, port=port, headers=[("X-Fasal-Instance", instance_id())]
            )
        )

        def open_when_ready():
            for _ in range(100):
                if server.started:
                    show(port)
                    return
                time.sleep(0.1)

        print(f"Starting FasalRakshak at http://{HOST}:{port}/", flush=True)
        threading.Thread(target=open_when_ready, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    launch()
