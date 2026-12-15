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
from backend.main import app, model, now, field, air


# Avoid all third-party requests, including on computers with station credentials.
def simulated_weather(lat, lon, today):
    return dict(
        source="Open-Meteo",
        time=now().isoformat(),
        temperature=24,
        humidity=74,
        rain=0,
        wind=10,
        lat=lat,
        lon=lon,
        forecast=[dict(day=str(today), low=21, high=30, rain=1)],
    )


field.fetch = simulated_weather
air.fetch = lambda profile: dict(
    model=dict(time=now().isoformat(), aqi=81, pm25=26, pm10=49),
    cpcb=dict(station="CPCB example", value=92, km=1.8, time=now().isoformat()),
    openaq=dict(
        station="Example station",
        value=22.7,
        km=2.1,
        provider="Test provider",
        time=now().isoformat(),
    ),
)


model()
sock = socket.socket()
sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True).start()
while not server.started:
    time.sleep(0.1)
with sync_playwright() as pw:
    b = pw.chromium.launch(
        channel=os.getenv("BROWSER_CHANNEL", "chrome"),
        ignore_default_args=["--hide-scrollbars"],
    )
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
            page.wait_for_timeout(300)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                page.locator("header").inner_text()
            )
            assert page.locator("header").bounding_box()["height"] < 165
            assert page.evaluate("""() => [...document.querySelectorAll(
                'html, body, aside, dialog, .scroll'
            )].every(el => getComputedStyle(el).scrollbarWidth === 'none')""")
            if page.locator(".brand").is_visible():
                assert page.locator(".brand").bounding_box()["height"] < 55
                assert page.locator("aside").evaluate("""nav => {
                    if (nav.scrollWidth > nav.clientWidth) return false;
                    return [...nav.querySelectorAll("button:not(.mobile)")].every(b => {
                        const label = [...b.childNodes].find(n => n.nodeType === 3);
                        const r = document.createRange();
                        r.selectNodeContents(label);
                        return r.getClientRects().length === 1 && b.scrollWidth <= b.clientWidth;
                    });
                }"""), page.viewport_size
            assert not errors, errors

        def shot(label):
            check()
            # A fixed photographic background follows the viewport. Capture actual
            # scroll positions so long pages are checked against the same lighting.
            page.screenshot(path=f"reference/{label}{width}.png")
            if label in (
                "overview",
                "Assess",
                "Monitor",
                "admin",
                "Reports",
                "Farms",
                "Plan",
                "Manage",
                "Act",
                "Predict",
            ):
                old = page.evaluate("scrollY")
                page.evaluate(
                    "window.scrollTo(0,document.documentElement.scrollHeight)"
                )
                check()
                page.screenshot(path=f"reference/{label}End{width}.png")
                page.evaluate("y=>window.scrollTo(0,y)", old)

        def click(t):
            page.get_by_role("button", name=t, exact=True).first.click()

        def nav(t):
            if width <= 900:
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
            page.set_viewport_size(dict(width=390, height=844))
            see("Create a farm")
            check()
            page.screenshot(path="reference/welcome390.png")
            page.set_viewport_size(dict(width=1440, height=930))
            see("Create a farm")
            shot("welcome")
            # Denial leaves the manual form usable and never opts in on its own.
            page.context.grant_permissions([])
            click("Use my location")
            see("Location permission denied")
            click("Enter coordinates")
            expect(page.locator("input[name=lat]")).to_be_focused()
            click("Use example inputs")
            click("Save farm")
            see("Find suitable crops")
            see("Automatic updates are off")
            click("Refresh now")
            see("Weather preview")
            see("Example station")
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
            expect(page.locator("input[name=yield_rate]")).to_have_value("1.9652")
            see("Historical estimate")
            for k, v in dict(
                yield_rate=3,
                price=20,
                seed=5000,
                fertilizer=10000,
                labour=20000,
                irrigation=5000,
                transport=5000,
                other=5000,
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
        # Check the compiled image and the frost on each visible dashboard layer.
        assert page.evaluate("""async () => {
            const url = getComputedStyle(document.body, '::before').backgroundImage;
            const image = new Image();
            image.src = url.slice(5, -2);
            await image.decode();
            return image.src.includes('sunset-farm') && image.naturalWidth > 0;
        }""")
        for selector in ("header", ".metrics .weather", ".metric", "article"):
            assert "blur(25px)" in page.locator(selector).first.evaluate(
                "e => getComputedStyle(e).backdropFilter"
            )
        shot("overview")
        page.emulate_media(reduced_motion="reduce")
        check()
        assert (
            page.locator(".content").evaluate("e=>getComputedStyle(e).animationName")
            == "none"
        )
        page.emulate_media(reduced_motion="no-preference")
        if width == 1440:
            for size in (320, 680, 768, 901, 1024, 1061, 1250, 1251, 1280):
                page.set_viewport_size(dict(width=size, height=900))
                check()
                page.screenshot(path=f"reference/width{size}.png")
            page.set_viewport_size(dict(width=1280, height=560))
            check()
            nav_panel = page.locator("aside")
            nav_panel.hover()
            page.mouse.wheel(0, 550)
            page.wait_for_function("document.querySelector('aside').scrollTop > 0")
            nav_panel.evaluate("nav => nav.scrollTop = 0")
            page.set_viewport_size(dict(width=width, height=930))
        page.locator(".metrics .weather").click()
        see("Latest saved weather")
        nav("Overview")
        click("View alerts")
        expect(page.get_by_role("dialog")).to_be_visible()
        shot("alerts")
        page.keyboard.press("Escape")
        expect(page.get_by_role("dialog")).not_to_be_visible()
        page.locator(".legend button").first.click()
        expect(page.locator(".legend button").first).to_have_attribute(
            "aria-pressed", "true"
        )
        if width == 390:
            click("Navigation")
            shot("menu")
            page.keyboard.press("Escape")
            check()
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
            shot(tab)
            if tab == "Monitor":
                click("View archive")
                chart = page.get_by_role("slider", name="Annual rainfall year")
                chart.press("Home")
                expect(chart).to_have_attribute("aria-valuetext", re.compile("^1901"))
                shot("archive")
        fill("key", "browser-test")
        click("Unlock")
        see("Model evaluation")
        expect(page.locator("summary").filter(has_text=".csv · Match")).to_have_count(4)
        page.locator("summary").filter(has_text="Confusion matrix").click()
        shot("admin")
        matrix = page.get_by_role("region", name="Confusion matrix")
        matrix.press("ArrowRight")
        page.wait_for_function(
            "document.querySelector('details .scroll').scrollLeft > 0"
        )
        if width == 1440:
            fill("name", "UI test reference")
            fill("note", "Temporary test record")
            click("Save reference")
            see("UI test reference")
            click("Remove")
            expect(page.get_by_role("dialog")).to_be_visible()
            click("Cancel")
            see("UI test reference")
            click("Remove")
            click("Remove reference")
            expect(page.get_by_role("button", name="Remove", exact=True)).to_have_count(
                0
            )
        click("Lock")
        see("Administrator access")
        if width == 390:
            nav("Monitor")
            fill("note", "Mobile visit")
            click("Save observation")
            see("Mobile visit")
            nav("Farms")
            page.context.set_geolocation(
                dict(latitude=18.52, longitude=73.86, accuracy=10)
            )
            page.context.grant_permissions(["geolocation"])
            fill("state", "")
            fill("district", "")
            click("Use my location")
            expect(page.get_by_text("Near Pune", exact=False)).to_be_visible(
                timeout=15000
            )
            expect(page.locator("input[name=state]")).to_have_value("Maharashtra")
            expect(page.locator("input[name=district]")).to_have_value("Pune")
            expect(page.locator("input[name=lat]")).to_have_value("18.52")
            page.locator("input[name=auto_weather]").check()
            shot("location")
            click("Save farm")
            see("Auto updates on")
            see("Example station")
            page.clock.install()
            page.reload()
            see("Example station")
            with page.expect_response(
                lambda r: "/weather?automatic=true" in r.url
            ) as due:
                page.clock.fast_forward(16 * 60 * 1000)
            assert due.value.ok
            see("65 mm rain")
            nav("Monitor")
            see("manual reading takes priority")
            click("Enter manually")
            expect(page.locator("input[name=temperature]")).to_be_focused()
            fill("temperature", 29)
            click("Refresh now")
            see("24°C")
            expect(page.locator("input[name=temperature]")).to_have_value("29")
            see("Reported PM2.5 average 92")
            page.locator(".airReadings").scroll_into_view_if_needed()
            shot("station")
            nav("Plan")
            fill("rainfall", 199)
            click("Use temperature & humidity")
            for name, value in [
                ("temperature", 24),
                ("humidity", 74),
                ("rainfall", 199),
            ]:
                expect(page.locator(f"input[name={name}]")).to_have_value(str(value))
            nav("Farms")
            page.locator("input[name=auto_weather]").uncheck()
            click("Save farm")
            see("Automatic updates are off")
        check()
        page.close()
        print("Browser passed", width)
    b.close()
server.should_exit = True
