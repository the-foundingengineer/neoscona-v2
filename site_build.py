"""Build a clean static preview from the same Flask/Jinja page catalogue."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urljoin

from flask import render_template

from app import app, PUBLIC_PAGES
from site_catalogue import ARTICLES, PAGES, PRODUCTS, validate_catalogue

ROOT = Path(__file__).resolve().parent


def _render(route, site_url, indexable=False):
    path = route["path"]
    canonical = urljoin(site_url.rstrip("/") + "/", path.lstrip("/"))
    common = {"route": route, "canonical_url": canonical, "site_url": site_url,
              "nav_pages": [page for page in PAGES if page.get("nav")],
              "products": PRODUCTS, "pms": next(item for item in PRODUCTS if item["id"] == "pms"),
              "contact_topic": "general", "contact_subject": "NEOSCONA product enquiry",
              "indexable": indexable}
    with app.test_request_context(path):
        if route["id"] == "home":
            return render_template("neoscona.html", **common)
        if route["id"] == "pricing":
            return render_template("pricing.html", **common)
        if route["id"] == "blog":
            return render_template("blog.html", posts=[], articles=ARTICLES, **common)
        content = PUBLIC_PAGES.get(route["id"], {})
        return render_template("page.html", page=content, **common)


def build_site(output, site_url, build_id=None, indexable=False):
    validate_catalogue()
    if not site_url.startswith("https://"):
        raise ValueError("SITE_URL must be an approved HTTPS origin.")
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing build path: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    build_id = build_id or os.environ.get("SITE_BUILD_ID") or _git_id()
    staging = Path(tempfile.mkdtemp(prefix=".neoscona-build-", dir=output.parent))
    try:
        for route in PAGES:
            relative = "index.html" if route["path"] == "/" else route["path"].strip("/") + "/index.html"
            destination = staging / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(_render(route, site_url, indexable), encoding="utf-8")
        (staging / "blog.html").write_text(
            "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"robots\" content=\"noindex\"><link rel=\"canonical\" href=\"/blog/\"><meta http-equiv=\"refresh\" content=\"0;url=/blog/\"><title>Insights | NEOSCONA</title><p>Insights have moved. <a href=\"/blog/\">Continue to NEOSCONA Insights</a>.</p><script>location.replace('/blog/'+location.search+location.hash)</script></html>",
            encoding="utf-8")
        with app.app_context():
            not_found = render_template("404.html", site_url=site_url,
                route={"title": "Page not found | NEOSCONA", "description": "The requested NEOSCONA page could not be found.", "path": "/404.html"},
                canonical_url=None, nav_pages=[page for page in PAGES if page.get("nav")],
                products=PRODUCTS, pms=next(item for item in PRODUCTS if item["id"] == "pms"),
                indexable=indexable)
        (staging / "404.html").write_text(not_found, encoding="utf-8")
        static_assets = ROOT / "static" / "site"
        if static_assets.exists():
            shutil.copytree(static_assets, staging / "static" / "site")
        paths = [route["path"] for route in PAGES]
        sitemap = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>", "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">"]
        sitemap.extend(f"  <url><loc>{urljoin(site_url.rstrip('/') + '/', path.lstrip('/'))}</loc></url>" for path in paths)
        sitemap.append("</urlset>")
        (staging / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
        robots_rule = "Allow: /" if indexable else "Disallow: /"
        (staging / "robots.txt").write_text(f"User-agent: *\n{robots_rule}\nSitemap: {site_url.rstrip('/')}/sitemap.xml\n", encoding="utf-8")
        aliases = {"/index.html": "/", "/blog.html": "/blog/"}
        (staging / "build.json").write_text(json.dumps({"build_id": build_id, "routes": paths, "aliases": aliases, "indexable": indexable}, indent=2) + "\n", encoding="utf-8")
        os.replace(staging, output)
        return {"build_id": build_id, "output": str(output), "routes": paths}
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _git_id():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unversioned-preview"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="New, unused output directory")
    parser.add_argument("--site-url", required=True, help="Approved HTTPS origin used for canonical metadata")
    parser.add_argument("--build-id", help="Reviewed build identifier (defaults to Git HEAD)")
    parser.add_argument("--allow-indexing", action="store_true", help="Allow search indexing only for an approved public release")
    args = parser.parse_args()
    result = build_site(args.output, args.site_url, args.build_id, args.allow_indexing)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
