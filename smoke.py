"""Exercise the production bundle from a nested Pages-style path."""

from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import threading, os
from playwright.sync_api import sync_playwright, expect

with (
    ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=".")
    ) as server,
    sync_playwright() as p,
):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = p.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    page.set_default_timeout(5000)
    page.goto(f"http://127.0.0.1:{server.server_port}/docs/")
    expect(page.get_by_text("100%", exact=True)).to_be_visible()
    page.get_by_label("Scenario").select_option(label="Lost cent")
    page.get_by_label("Defect status").select_option(label="Investigating")
    page.get_by_label("Result", exact=True).select_option(label="Failed")
    expect(page.locator("button.row")).to_have_count(4)
    page.get_by_label("Search tests").fill("mixed")
    expect(page.locator("button.row")).to_have_count(1)
    page.locator("button.row").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    with page.expect_download() as d:
        page.get_by_text("Export CSV").click()
    assert len(d.value.path().read_text().splitlines()) == 2
    page.reload()
    page.get_by_label("Scenario").select_option(label="Lost cent")
    expect(page.get_by_label("Defect status")).to_have_value("Investigating")
    for width in (390, 1280):
        page.set_viewport_size(dict(width=width, height=900))
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        if os.getenv("PREVIEW"):
            page.screenshot(path=f"/tmp/tf{width}.png")
    browser.close()
    server.shutdown()
