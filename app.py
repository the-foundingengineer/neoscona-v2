from flask import Flask, render_template, request, redirect, url_for, abort
import hmac
import psycopg2
from psycopg2.extras import RealDictCursor
import os

app = Flask(__name__)

PUBLIC_PAGES = {
    "company": {
        "eyebrow": "Company", "title": "Software for the people behind essential operations.",
        "intro": "NEOSCONA is building focused enterprise software and automation capabilities. Maritime is the first product area being developed and validated.",
        "status": "Company overview",
        "sections": [("Build for real work", "Products should fit the decisions, records and constraints people already carry in their work."),
                     ("Earn trust through evidence", "Capabilities and product status should be clear, reviewable and tied to what is actually available.")],
    },
    "maritime": {
        "eyebrow": "NEOSCONA Maritime", "title": "Maintenance work with its context in view.",
        "intro": "NEOSCONA PMS is a local-first maritime maintenance workbench in pilot development, bringing equipment, planned work, spares, procurement and operational records into a connected workflow.",
        "status": "Pilot development · not production approved",
        "sections": [("Equipment and maintenance", "Organize vessel equipment, plans, counter readings, defects and job history with traceable changes."),
                     ("Inventory and procurement", "Connect spares demand, reservations, purchase evidence and receipt inspection to maintenance work."),
                     ("Operational records", "Keep logbook, assurance and project evidence connected to their source records. Vessel-specific procedures and acceptance remain under validation.")],
    },
    "automation": {
        "eyebrow": "NEOSCONA Automation", "title": "Automation designed around human accountability.",
        "intro": "Voice, Reva, Reach and Flow are portfolio concepts. Their implementations, availability and support status are under review.",
        "status": "Concepts under review",
        "sections": [("Voice", "Voice interaction and telephone automation concept."),
                     ("Reva", "Real-estate lead qualification concept."),
                     ("Reach and Flow", "Customer communications and workflow automation concepts.")],
    },
    "platform": {
        "eyebrow": "Platform principles", "title": "Connect information while keeping ownership clear.",
        "intro": "NEOSCONA products are being shaped around explicit data boundaries, traceable records and human approval for consequential actions.",
        "status": "Design principles",
        "sections": [("Clear ownership", "Each product capability should have a defined owner for its records, decisions and support."),
                     ("Useful offline behavior", "The maritime pilot is local-first; ordinary onboard maintenance must not depend on internet access."),
                     ("Human approval", "Automation may help prepare work, but must not bypass authorized review or commit consequential maritime decisions.")],
    },
    "contact": {
        "eyebrow": "Contact", "title": "Start a conversation about your operation.",
        "intro": "We welcome conversations with prospective users and partners while the product portfolio is being validated.",
        "status": "Product enquiries",
        "sections": [("Email", "Use the link below to contact the NEOSCONA team. Please do not send sensitive vessel, crew or operational records by email.")],
    },
}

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
    """Return blog posts, or an empty list if the DB is unreachable."""
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT * FROM posts ORDER BY created_at DESC")
        posts = cur.fetchall()
        cur.close()
        conn.close()
        return posts
    except Exception:
        # Driver exceptions can contain a full connection URL and its password.
        app.logger.warning("Blog database unavailable; serving an empty list.")
        return []


@app.route("/")
def index():
    return render_template("neoscona.html")


@app.route("/<page>")
def public_page(page):
    content = PUBLIC_PAGES.get(page)
    if content is None:
        abort(404)
    return render_template("page.html", page=content)


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


@app.route("/blog")
def blog():
    return render_template("blog.html", posts=fetch_posts())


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
            "INSERT INTO posts (title, category, content, image_url) VALUES (%s, %s, %s, %s)",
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
