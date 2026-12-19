"""Public-safe corporate page and product catalogue shared by preview/build."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _read(name):
    return json.loads((ROOT / "content" / name).read_text(encoding="utf-8"))


PAGES = _read("pages.json")
PRODUCTS = _read("products.json")
ARTICLES = _read("articles.json")
PAGE_BY_PATH = {page["path"]: page for page in PAGES}
PAGE_BY_ID = {page["id"]: page for page in PAGES}
PRODUCT_BY_ID = {product["id"]: product for product in PRODUCTS}


def validate_catalogue():
    if len(PAGE_BY_PATH) != len(PAGES) or len(PAGE_BY_ID) != len(PAGES):
        raise ValueError("Public page paths and IDs must be unique.")
    if PAGE_BY_PATH.get("/") is None or PAGE_BY_ID["home"]["path"] != "/":
        raise ValueError("A root homepage route is required.")
    for page in PAGES:
        if not page["path"].startswith("/") or ".." in page["path"]:
            raise ValueError(f"Invalid public route: {page['path']}")
        if not page.get("title") or not page.get("description"):
            raise ValueError(f"Page metadata is required: {page['id']}")
    for product in PRODUCTS:
        if product["family"] not in {"Maritime", "Automation"}:
            raise ValueError(f"Invalid product family: {product['id']}")
        if not product.get("status") or not product.get("cta_path", "").startswith("/contact?"):
            raise ValueError(f"Product status and contact CTA are required: {product['id']}")
    article_slugs = [article["slug"] for article in ARTICLES]
    if len(set(article_slugs)) != len(article_slugs):
        raise ValueError("Article slugs must be unique.")
    return True


validate_catalogue()
