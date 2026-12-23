# NEOSCONA corporate site

The corporate site is built from the Flask/Jinja templates and a reviewed JSON
catalogue. NEOSCONA is the parent enterprise technology brand, Maritime is the
flagship division, NEOSCONA Maintenance is the lead Maritime product, and
Automation is the second product family. “PMS” remains the category term for a
planned maintenance system and the stable legacy route is `/maritime/pms`.

## Local preview

For a one-command local preview of both the corporate site and NEOSCONA
Maintenance workspace, run `..\pms\Run NEOSCONA Suite.cmd` from Windows
Explorer or PowerShell. The site uses `http://127.0.0.1:8764/` and the
workspace uses `http://127.0.0.1:8765/`. The combined launcher starts both
services in minimized command windows and opens both pages in your browser.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q
$env:SITE_URL = "https://preview.example.invalid"
.\.venv\Scripts\python.exe site_build.py --output "$env:TEMP\neoscona-preview-unique" --site-url $env:SITE_URL --build-id local-preview
```

The builder refuses to overwrite an existing output folder and writes no files
to the repository root. Builds are non-indexable by default. Do not enable
indexing or use a production hostname until the publisher and release owner
approve the copy, host, policies, media and contact process. `PUBLIC_INDEXING_ENABLED`
is false unless explicitly set to `true`; do not enable it for preview.

For a local Flask view, install the same requirements and run:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 8765
```

The database is not required for routes or the static preview. `/blog` shows
only entries explicitly approved and scheduled in its editorial database. The
admin route is hidden unless `ADMIN_TOKEN` is configured, accepts only a Bearer
header, and saves drafts. Never pass credentials in a URL or commit them.

## Checks

Pull requests run the Python suite, browser checks at mobile/tablet/desktop
widths, static build and dependency audit. Gitleaks checks current and previous
Git history. A known historical credential exposure may keep that job blocked
until its provider-side rotation/revocation and repository-history response
are confirmed; the secret is not repeated here.

See [`docs/publication-runbook.md`](docs/publication-runbook.md) for staging,
release gates and rollback. A local preview is not a production release.
