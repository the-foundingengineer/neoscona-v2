from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading

import pytest
from werkzeug.serving import make_server

import app as website
from site_build import build_site

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # optional for a production-only dependency install
    sync_playwright = None


@pytest.fixture(scope="module")
def site_url():
    website.fetch_posts = lambda: []
    server = make_server("127.0.0.1", 0, website.app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=3)


def _browser(playwright):
    for path in (Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                 Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")):
        if path.exists():
            return playwright.chromium.launch(headless=True, executable_path=str(path))
    return playwright.chromium.launch(headless=True)


@pytest.mark.skipif(sync_playwright is None, reason="Install requirements-dev.txt for browser checks")
def test_responsive_widths_navigation_contact_and_legacy_fragments(site_url):
    with sync_playwright() as playwright:
        browser = _browser(playwright)
        page = browser.new_page()
        for width in (320, 360, 390, 720, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            response = page.goto(site_url + "/")
            assert response.status == 200
            assert page.get_by_role("heading", name="Plan maintenance and track spares across your tug fleet.").is_visible()
            assert page.get_by_text("not production approved").first.is_visible()
            assert page.locator("html").evaluate("el => el.scrollWidth <= window.innerWidth")
            assert page.locator('img[src="/static/site/brand/neoscona.svg"]').first.evaluate("el => el.complete && el.naturalWidth > 0")
        page.keyboard.press("Tab")
        assert page.locator(".skip-link").evaluate("el => document.activeElement === el")
        assert not page.evaluate("performance.getEntriesByType('resource').some(r => r.name.includes('sorting'))")
        page.get_by_role("button", name="Automation", exact=True).click()
        assert page.get_by_role("heading", name="From enquiry to action.").is_visible()
        assert page.locator(".hero + #automation").count() == 1
        assert page.locator(".divisions button").last.get_attribute("aria-pressed") == "true"
        page.emulate_media(reduced_motion="reduce")
        assert page.locator(".hero-art canvas").is_visible()
        page.get_by_role("button", name="Maritime", exact=True).click()
        assert page.locator(".hero + #maritime").count() == 1
        explore = page.locator(".family-menu")
        assert explore.count() == 1
        explore.locator("summary").click()
        assert explore.get_by_role("link", name="NEOSCONA for Maritime").is_visible()
        assert explore.get_by_role("link", name="Maintenance").is_visible()
        assert explore.get_by_role("link", name="Automation").is_visible()
        page.keyboard.press("Escape")
        assert explore.get_attribute("open") is None
        page.locator("#maritime").scroll_into_view_if_needed()
        assert page.locator(".site-header").evaluate("el => getComputedStyle(el).position") == "sticky"
        assert page.locator(".site-header").evaluate("el => getComputedStyle(el).backdropFilter") != "none"
        page.wait_for_function("document.querySelector('.site-header').classList.contains('is-scrolled')")
        assert "is-scrolled" in page.locator(".site-header").get_attribute("class")
        assert page.locator(".site-header").bounding_box()["y"] == 0
        page.locator("summary", has_text="Reserve the spare").click()
        assert page.locator('[data-field="value2"]').inner_text() == "0 of 1"
        page.set_viewport_size({"width": 360, "height": 780})
        page.goto(site_url + "/")
        menu = page.locator("details.mobile-nav")
        assert menu.is_visible()
        menu.locator("summary").click()
        assert menu.get_attribute("open") is not None
        page.keyboard.press("Escape")
        assert menu.get_attribute("open") is None
        assert menu.locator("summary").evaluate("el => document.activeElement === el")
        page.goto(site_url + "/maritime/pms")
        page.locator(".journey-cta").get_by_role("link", name="Request a guided pilot").click()
        assert page.url.endswith("/contact?topic=trial")
        mail_link = page.locator('.contact-option a[href^="mailto:"][href*="Maritime%20maintenance"]')
        assert mail_link.is_visible()
        assert "subject=Maritime%20maintenance%20pilot%20enquiry" in mail_link.get_attribute("href")
        assert page.get_by_role("heading",name="Already have a workspace?").is_visible()
        page.goto(site_url + "/pricing")
        assert page.locator("#per-vessel").inner_text() == "$225"
        assert page.locator("#annual-total").inner_text() == "Estimated annual subscription $2,700"
        page.locator("#vessel-count").fill("3")
        assert page.locator("#fleet-total").inner_text() == "$675"
        assert page.locator("#annual-total").inner_text() == "Estimated annual subscription $8,100"
        for option in page.locator(".price-option input").all():
            option.check()
        assert page.locator("#per-vessel").inner_text() == "$510"
        assert page.locator("#fleet-total").inner_text() == "$1,530"
        page.locator("#vessel-count").fill("0")
        assert page.locator("#vessel-count").get_attribute("aria-invalid") == "true"
        assert "1 to 500" in page.locator("#price-validation").inner_text()
        for option in page.locator(".price-option input").all():
            option.uncheck()
        page.locator("#vessel-count").fill("1")
        assert page.locator("#per-vessel").inner_text() == "Select a module"
        page.goto(site_url + "/index.html#workers")
        assert page.url.endswith("/#workers")
        assert page.locator("#workers").count() == 1
        page.goto(site_url + "/blog.html")
        assert page.url.endswith("/blog")
        assert page.get_by_text("No reviewed articles are published yet.").is_visible()
        no_script = browser.new_page(viewport={"width": 390, "height": 780}, java_script_enabled=False)
        no_script.goto(site_url + "/")
        assert no_script.locator(".hero-art img").is_visible()
        assert no_script.locator(".divisions a").last.get_attribute("href") == "#automation"
        no_script.locator("details.mobile-nav summary").click()
        assert no_script.get_by_role("link", name="NEOSCONA for Maritime").is_visible()
        no_script.get_by_role("link", name="NEOSCONA for Maritime").click()
        assert no_script.url.endswith("/maritime")
        browser.close()


@pytest.mark.skipif(sync_playwright is None, reason="Install requirements-dev.txt for browser checks")
def test_static_preview_contact_topics_and_legacy_blog_alias(tmp_path):
    output = tmp_path / "static-preview"
    build_site(output, "https://preview.example.invalid", "browser-static-preview")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(output)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as playwright:
            browser = _browser(playwright)
            page = browser.new_page(viewport={"width": 390, "height": 780})
            root = f"http://127.0.0.1:{server.server_port}"
            page.goto(root + "/contact/?topic=pms")
            selected = page.locator('.contact-option[aria-current="true"]')
            assert selected.locator(".topic-choice").inner_text().startswith("Maritime · Maintenance")
            assert "Maritime%20maintenance%20pilot%20enquiry" in selected.locator('a[href^="mailto:"]').get_attribute("href")
            page.goto(root + "/blog.html#portfolio")
            page.wait_for_url("**/blog/#portfolio")
            assert page.get_by_text("No reviewed articles are published yet.").is_visible()
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=3)
