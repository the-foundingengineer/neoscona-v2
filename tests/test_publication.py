from html import unescape
import json
import gzip
from pathlib import Path

import pytest

from app import app
from site_build import build_site
from site_catalogue import PAGES, PRODUCTS, validate_catalogue


def test_catalogue_routes_and_product_statuses_are_unique_and_complete():
    assert validate_catalogue()
    client = app.test_client()
    for page in PAGES:
        response = client.get(page["path"])
        assert response.status_code == 200, page["path"]
        assert page["description"].encode() in response.data
    assert len({page["path"] for page in PAGES}) == len(PAGES)
    pms = next(product for product in PRODUCTS if product["id"] == "pms")
    assert pms["family"] == "Maritime" and "not production approved" in pms["status"]
    assert {p["family"] for p in PRODUCTS} == {"Maritime", "Automation"}
    assert {p["id"] for p in PRODUCTS if p["family"] == "Automation"} == {"voice", "reva", "reach", "flow"}


def test_static_build_is_database_independent_allowlisted_and_nested(tmp_path):
    output = tmp_path / "preview"
    built = build_site(output, "https://preview.example.invalid", "WEB02-test")
    assert built["build_id"] == "WEB02-test"
    assert (output / "index.html").is_file()
    assert (output / "maritime" / "index.html").is_file()
    assert (output / "maritime" / "pms" / "index.html").is_file()
    assert (output / "automation" / "index.html").is_file()
    assert (output / "blog" / "index.html").is_file()
    assert (output / "404.html").is_file()
    for path in output.rglob("*.html"):
        assert chr(0x2014) not in unescape(path.read_text(encoding="utf-8")), path
    assert "canonical" in (output / "maritime" / "pms" / "index.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex,nofollow"' in (output / "index.html").read_text(encoding="utf-8")
    assert (output / "static/site/og-neoscona.png").is_file()
    assert (output / "static/site/illustrations/scene-review.svg").is_file()
    assert "https://preview.example.invalid/maritime/pms" in (output / "sitemap.xml").read_text(encoding="utf-8")
    assert "sitemap.xml" in (output / "robots.txt").read_text(encoding="utf-8")
    assert not (output / "admin.html").exists()
    assert not (output / "CNAME").exists()
    manifest = json.loads((output / "build.json").read_text(encoding="utf-8"))
    assert manifest["routes"] == [page["path"] for page in PAGES]
    assert manifest["indexable"] is False
    assert manifest["aliases"] == {"/index.html": "/", "/blog.html": "/blog/"}
    assert "Disallow: /" in (output / "robots.txt").read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        build_site(output, "https://preview.example.invalid", "retry")


def test_static_build_requires_explicit_https_origin_and_unknown_paths_stay_404(tmp_path):
    with pytest.raises(ValueError, match="HTTPS"):
        build_site(tmp_path / "bad", "http://example.invalid")
    assert app.test_client().get("/unlisted/nested/page").status_code == 404
    indexed = build_site(tmp_path / "approved", "https://preview.example.invalid", "WEB02-indexed", indexable=True)
    assert indexed["build_id"] == "WEB02-indexed"
    assert 'name="robots" content="noindex,nofollow"' not in (tmp_path / "approved/index.html").read_text(encoding="utf-8")
    assert "Allow: /" in (tmp_path / "approved/robots.txt").read_text(encoding="utf-8")


def test_shared_shell_has_local_assets_accessible_navigation_and_brand_hierarchy():
    page = app.test_client().get("/").data.decode()
    assert '<meta name="neoscona-site-shell" content="corporate-site-v1">' in page
    assert 'href="/maritime/pms"' in page and 'href="/automation"' in page
    assert 'aria-label="Main navigation"' in page
    assert 'aria-label="Mobile navigation"' in page
    assert '<details class="mobile-nav">' in page
    assert 'class="skip-link" href="#main-content"' in page
    assert 'id="main-content" tabindex="-1"' in page
    assert 'src="/static/site/brand/neoscona.svg"' in page
    assert "fonts.googleapis.com" not in page
    assert "NEOSCONA for Maritime" in page
    assert "Who takes the next call?" in page
    assert "Explore Maintenance" in page
    assert "Products" in page and "Request a guided pilot" in page
    assert "fonts.googleapis.com" not in page and "material-symbols" not in page
    css = (Path(app.root_path) / "static/site/site.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion:reduce" in css and "focus-visible" in css
    assert "max-width:900px" in css and "max-width:390px" in css
    script = (Path(app.root_path) / "static/site/site.js").read_text(encoding="utf-8")
    assert 'event.key === "Escape"' in script
    assert 'removeAttribute("open")' in script


def test_homepage_transfer_budgets():
    root = Path(app.root_path)
    html = app.test_client().get("/").data
    script = (root / "static/site/site.js").read_bytes()
    assert b".webp" not in html
    resources = [html, (root / "static/site/particles.js").read_bytes(),
                (root / "static/site/illustrations/vessel.svg").read_bytes(), (root / "static/site/site.css").read_bytes(), script,
                (root / "static/site/brand/neoscona.svg").read_bytes(),
                (root / "static/site/favicon.svg").read_bytes()]
    compressed_transfer_estimate = sum(len(gzip.compress(data, mtime=0)) for data in resources)
    assert compressed_transfer_estimate <= 30_000
    assert len(gzip.compress(script, mtime=0)) <= 100_000


def test_maritime_journey_is_synthetic_connected_and_has_contact_fallback():
    client = app.test_client()
    for path in ("/maritime", "/maritime/pms"):
        response = client.get(path)
        body = response.data.decode()
        assert response.status_code == 200
        assert "synthetic tug" in body
        assert "WO-2041" in body and "FLT-07" in body
        for scene in ("assignment", "spares", "execution", "review"):
            assert f'id="{scene}"' in body
        assert "/contact?topic=trial" in body
        assert "mailto:hello@neoscona.xyz?subject=Maritime%20maintenance%20pilot%20enquiry" in body
        assert "not evidence that every capability is production ready" in body
    assert client.get("/static/site/illustrations/scene-plan.svg").status_code == 200


def test_contact_topic_allowlist_and_legacy_redirects_preserve_fragment_path():
    client = app.test_client()
    pms = client.get("/contact?topic=pms").data.decode()
    assert 'href="mailto:hello@neoscona.xyz?subject=Maritime%20maintenance%20pilot%20enquiry"' in pms
    assert "topic=pms" in pms
    attack = client.get("/contact?topic=pms%0d%0aBcc%3Aattacker%40example.invalid").data.decode()
    assert "Bcc%3Aattacker" not in attack and "attacker@example.invalid" not in attack
    assert 'class="contact-option selected" aria-current="true"><a class="topic-choice" href="/contact?topic=general"' in attack
    # Fragments are browser-only and are not sent to the server.
    assert client.get("/index.html#automation").headers["Location"] == "/"
    assert client.get("/blog.html#old-post").headers["Location"] == "/blog"
    homepage = client.get("/").data.decode()
    for anchor in ("maritime", "automation", "platform", "contact", "workers", "enterprise", "marketplace", "services", "process", "portfolio"):
        assert f'id="{anchor}"' in homepage


def test_blog_empty_state_and_saved_posts_are_escaped(monkeypatch):
    import app as website

    monkeypatch.setattr(website, "fetch_posts", lambda: [])
    empty = website.app.test_client().get("/blog").data.decode()
    assert "No reviewed articles are published yet." in empty
    assert "parking" not in empty.lower() and "web3" not in empty.lower()
    monkeypatch.setattr(website, "fetch_posts", lambda: [{"title": "<script>x</script>", "content": "<img src=x onerror=alert(1)>", "category": "Synthetic", "created_at": "2026-12-18"}])
    rendered = website.app.test_client().get("/blog").data.decode()
    assert "&lt;script&gt;" in rendered and "&lt;img" in rendered
    assert "<script>x</script>" not in rendered


def test_editorial_feed_requires_explicit_publication_state(monkeypatch):
    import app as website

    class Cursor:
        def execute(self, query, params):
            assert "publication_status = %s" in query
            assert "published_at <= now()" in query
            assert params == ("published",)

        def fetchall(self):
            return []

        def close(self):
            pass

    class Connection:
        def cursor(self, **kwargs):
            return Cursor()

        def close(self):
            pass

    monkeypatch.setattr(website, "get_db_connection", lambda: Connection())
    assert website.fetch_posts() == []
    initializer = (Path(website.app.root_path) / "init_db.py").read_text(encoding="utf-8")
    assert "publication_status TEXT NOT NULL DEFAULT 'draft'" in initializer
    assert "os.environ.get(\"DB_PASS\")" in initializer
    assert "IGOSDP2022" not in initializer

def test_maritime_sales_routes_connect_cards_and_enquiry():
    client = app.test_client()
    maritime = client.get("/maritime").data.decode()
    assert 'href="/contact?topic=maritime"' in maritime
    assert 'href="/contact?topic=trial"' in maritime
    assert "Discuss the Maritime suite" in maritime
    assert 'id="module-maintenance"' in maritime
    assert 'id="module-inventory"' in maritime and 'id="module-procurement"' in maritime
    assert "NEOSCONA Maintenance" in maritime
    assert maritime.count('class="module-card ') == 6
    contact = client.get("/contact?topic=maritime").data.decode()
    assert 'class="contact-option selected" aria-current="true"><a class="topic-choice" href="/contact?topic=maritime"' in contact
    assert "Maritime%20suite%20enquiry" in contact

def test_pricing_page_draft_and_trial_request():
    client = app.test_client()
    page = client.get("/pricing").data.decode()
    assert "Draft rates for review" in page
    assert 'id="vessel-count"' in page
    assert page.count('data-rate="') == 6
    assert 'href="/contact?topic=trial"' in page
    assert "No purchase or automatic trial setup occurs here" in page
    assert 'data-rate="150"' in page and 'data-rate="75"' in page
    trial = client.get("/contact?topic=trial").data.decode()
    assert "Maritime%20guided%20pilot%20request" in trial
