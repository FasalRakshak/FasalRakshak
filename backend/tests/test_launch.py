import os
import socket
import subprocess
import sys
import time
from scripts import launch


def test_reuse_and_fallback(monkeypatch, tmp_path):
    # Simulate a different service blocking the preferred port.
    with socket.socket() as busy, socket.socket() as free:
        busy.bind((launch.HOST, 0))
        free.bind((launch.HOST, 0))
        ports = [busy.getsockname()[1], free.getsockname()[1]]
        free.close()
        env = dict(
            os.environ,
            FASAL_DB="sqlite:///" + (tmp_path / "launch.db").as_posix(),
            FASAL_ADMIN="test-only",
            FASAL_NO_BROWSER="1",
        )
        monkeypatch.setenv("FASAL_DB", env["FASAL_DB"])
        code = f"from scripts import launch;launch.range=lambda *a: {ports} if len(a)==2 else range(*a);launch.launch()"
        proc = subprocess.Popen([sys.executable, "-c", code], env=env)
        try:
            for _ in range(30):
                if launch.running(ports[1]):
                    break
                assert proc.poll() is None
                time.sleep(0.2)
            assert launch.running(ports[1])
            with monkeypatch.context() as context:
                context.setattr(launch, "instance_id", lambda: "other-copy")
                assert not launch.running(ports[1])
            result = subprocess.run(
                [sys.executable, "-c", code],
                env=env,
                capture_output=True,
                text=True,
                timeout=12,
                check=True,
            )
            assert "already running" in result.stdout
            assert str(ports[1]) in result.stdout
        finally:
            proc.terminate()
            proc.wait(timeout=10)
