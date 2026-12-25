"""District 21's District Recognition Goals card, as a picture -> docs/d/21/goals.png.

HubSpot's District Trio dashboard shows this file from the live site, so each
weekly run updates it there with no key. Reads the built docs/, so run it after
the rebuild. Needs Chromium: uv run playwright install chromium

    uv run scripts/goals_picture.py
"""
import os, sys, functools, http.server, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DISTRICT = "21"
OUT = C.p("docs", "d", DISTRICT, "goals.png")


class Quiet(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"       # keep-alive, or the burst of modules gets reset

    def log_message(self, *args):
        pass


def main():
    handler = functools.partial(Quiet, directory=C.p("docs"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1240, "height": 1600},
                                device_scale_factor=2, color_scheme="light")
        # Only our own files: no visit counted, no wait on map tiles.
        page.route(lambda url: not url.startswith(base), lambda route: route.abort())
        page.goto(f"{base}?d={DISTRICT}&lang=en", wait_until="networkidle")
        page.locator("#distGoals").screenshot(path=OUT)
        browser.close()
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
