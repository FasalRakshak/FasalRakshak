"""Exercise the compiled application with a private SQLite file and no external requests."""

import os
import re
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

Path("reference").mkdir(exist_ok=True)
folder = Path(tempfile.mkdtemp())
os.environ["FASAL_DB"] = "sqlite:///" + (folder / "browser.db").as_posix()
os.environ["FASAL_ADMIN"] = "browser-test"
from backend.main import app, model

model()
sock = socket.socket()
sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True).start()
while not server.started:
    time.sleep(0.1)
with sync_playwright() as pw:
    b = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
    for width in (1440, 390):
        page = b.new_page(viewport=dict(width=width, height=930))
        errors = []
        page.route(
            "**/*",
            lambda route: route.continue_()
            if route.request.url.startswith(f"http://127.0.0.1:{port}/")
            else route.abort(),
        )
        page.on("pageerror", lambda e: (print(e, e.stack), errors.append(str(e))))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        page.set_default_timeout(4000)

        def check():
            page.wait_for_timeout(150)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                page.locator("header").inner_text()
            )
            assert not errors, errors

        def shot(label):
            check()
            page.screenshot(path=f"reference/{label}{width}.png", full_page=True)

        def click(t):
            page.get_by_role("button", name=t, exact=True).first.click()

        def nav(t):
            if width < 900:
                click("Navigation")
            page.locator("aside button").filter(
                has_text=re.compile("^" + t)
            ).first.click()
            check()

        def fill(k, v):
            page.locator(f'input[name="{k}"]').first.fill(str(v))

        def see(t):
            expect(
                page.get_by_text(t, exact=False).filter(visible=True).first
            ).to_be_visible()

        page.goto(f"http://127.0.0.1:{port}/")
        if width == 1440:
            see("Create a farm")
            shot("welcome")
            click("Use example inputs")
            click("Save farm")
            see("Find suitable crops")
            nav("Farms")
            fill("name", "Example Farm")
            click("Save farm")
            see("Example Farm")
            nav("Plan")
            for k, v in dict(temperature=21, humidity=82, rainfall=203).items():
                fill(k, v)
            click("Rank crops")
            see("Ranked candidates")
            shot("plan")
            click("Start new cycle")
            check()
            see("Activity reminders")
            page.locator("input[type=checkbox]").first.click()
            see("3 open")
            nav("Monitor")
            for k, v in dict(temperature=26, humidity=89, rain=65).items():
                fill(k, v)
            click("Save weather")
            see("65 mm rain")
            fill("note", "Visited field")
            click("Save observation")
            see("Visited field")
            click("View archive")
            page.locator(".bars").wait_for()
            nav("Predict")
            see("Heavy rain or stronger")
            nav("Act")
            see("drainage outlets")
            nav("Assess")
            for k, v in dict(
                yield_rate=3,
                price=20,
                seed=50000,
                fertilizer=0,
                labour=0,
                irrigation=0,
                transport=0,
                other=0,
            ).items():
                fill(k, v)
            click("Calculate & save")
            see("70,000")
            nav("Reports")
            with page.expect_download() as d:
                click("Download summary")
            assert "70000" in d.value.path().read_text(encoding="utf8")
            page.reload()
        see("70,000")
        shot("overview")
        for tab in [
            "Farms",
            "Plan",
            "Manage",
            "Monitor",
            "Predict",
            "Act",
            "Assess",
            "Reports",
            "Administration",
        ]:
            nav(tab)
        fill("key", "browser-test")
        click("Unlock")
        see("Model evaluation")
        page.locator("summary").filter(has_text="Confusion matrix").click()
        shot("admin")
        click("Lock")
        see("Administrator access")
        if width == 390:
            nav("Monitor")
            fill("note", "Mobile visit")
            click("Save observation")
            see("Mobile visit")
        check()
        page.close()
        print("Browser passed", width)
    b.close()
server.should_exit = True
