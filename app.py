from flask import Flask, render_template, request, redirect, url_for, abort, current_app
import hmac
import psycopg2
from psycopg2.extras import RealDictCursor
import os

app = Flask(__name__)
app.config["PUBLIC_INDEXING_ENABLED"] = os.environ.get("PUBLIC_INDEXING_ENABLED", "").lower() == "true"

from site_catalogue import ARTICLES, PAGE_BY_ID, PAGE_BY_PATH, PAGES, PRODUCTS
PUBLIC_PAGES = {page["id"]: page for page in PAGES if page["id"] not in {"home", "blog"}}


def page_context(page):
    configured_url = current_app.config.get("SITE_URL") or os.environ.get("SITE_URL", "")
    base = configured_url.rstrip("/") if configured_url.startswith("https://") else ""
    topic = request.args.get("topic", "")
    subjects = {"trial": "Maritime guided pilot request", "maritime": "Maritime suite enquiry", "pms": "Maritime maintenance pilot enquiry", "automation": "Automation enquiry",
                "technical": "Technical enquiry", "general": "NEOSCONA product enquiry"}
    selected_topic = topic if topic in subjects else "general"
    return {"route": page, "canonical_url": base + page["path"] if base else None,
            "site_url": base, "nav_pages": [item for item in PAGES if item.get("nav")],
            "products": PRODUCTS, "pms": next(item for item in PRODUCTS if item["id"] == "pms"),
            "contact_topic": selected_topic, "contact_subject": subjects[selected_topic],
            "indexable": current_app.config.get("PUBLIC_INDEXING_ENABLED", False)}

# ─── Database config ──────────────────────────────────────────────────────────
# On Railway, set DATABASE_URL (Postgres plugin provides it automatically).
# Locally, falls back to individual DB_* vars, then to local defaults.
# The marketing site (/) never needs the DB — it degrades gracefully so the
# landing page is always served even if Postgres is unavailable.
DATABASE_URL = os.environ.get("DATABASE_URL")

DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASS = os.environ.get("DB_PASS", "")
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "neoscona_db")

# Admin route is gated behind a token so the public deploy can't be edited by anyone.
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")


def get_db_connection():
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    return psycopg2.connect(
        user=DB_USER, password=DB_PASS, host=DB_HOST, port=DB_PORT, dbname=DB_NAME
    )


def fetch_posts():
    """Return only approved, scheduled editorial posts or an empty list."""
    try:
        conn = get_db_connection()
        try:
            cur = conn.cursor(cursor_factory=RealDictCursor)
            try:
                cur.execute("SELECT * FROM posts WHERE publication_status = %s AND published_at <= now() ORDER BY published_at DESC", ("published",))
                posts = cur.fetchall()
            finally:
                cur.close()
        finally:
            conn.close()
        return posts
    except Exception:
        # Driver exceptions can contain a full connection URL and its password.
        app.logger.warning("Blog database unavailable; serving an empty list.")
        return []


@app.route("/")
def index():
    page = PAGE_BY_ID["home"]
    return render_template("neoscona.html", **page_context(page))


@app.route("/index.html")
def legacy_index():
    return redirect(url_for("index"), code=301)


@app.route("/<path:page_path>")
def public_page(page_path):
    content = PAGE_BY_PATH.get("/" + page_path)
    if content is None:
        abort(404)
    if content["id"] == "pricing":
        return render_template("pricing.html", **page_context(content))
    if content["id"] == "blog":
        return redirect(url_for("blog"))
    return render_template("page.html", page=content, **page_context(content))


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


@app.errorhandler(404)
def not_found(_error):
    page = {"id": "not-found", "path": "", "title": "Page not found | NEOSCONA",
            "description": "The requested NEOSCONA page could not be found."}
    return render_template("404.html", **page_context(page)), 404


@app.route("/blog")
def blog():
    page = PAGE_BY_ID["blog"]
    return render_template("blog.html", posts=fetch_posts(), articles=ARTICLES,
                           **page_context(page))


@app.route("/blog.html")
def legacy_blog():
    return redirect(url_for("blog"), code=301)


@app.route("/admin", methods=("GET", "POST"))
def admin():
    # Fail closed when no secret is configured. Accept it only in an
    # Authorization header, never in a URL where proxies/browser history log it.
    supplied = request.headers.get("Authorization", "")
    token = supplied[7:] if supplied.startswith("Bearer ") else ""
    if not ADMIN_TOKEN or not hmac.compare_digest(token, ADMIN_TOKEN):
        abort(404)

    if request.method == "POST":
        title = request.form["title"]
        category = request.form["category"]
        content = request.form["content"]
        image_url = request.form["image_url"]

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO posts (title, category, content, image_url, publication_status) VALUES (%s, %s, %s, %s, 'draft')",
            (title, category, content, image_url),
        )
        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for("blog"))

    return render_template("admin.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true", "yes")
    app.run(host="0.0.0.0", port=port, debug=debug)
