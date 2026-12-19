"""Render the reviewed brand asset into a deterministic 1200x630 social card."""
import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "static" / "site" / "og-neoscona.png"
LOGO = ROOT / "static" / "site" / "brand" / "neoscona.svg"


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite social preview: {OUTPUT}")
    encoded_logo = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><style>
      *{{box-sizing:border-box}}body{{margin:0;width:1200px;height:630px;background:#10191c;color:#f1f4f2;font-family:Arial, sans-serif;overflow:hidden}}
      main{{position:relative;width:100%;height:100%;padding:74px 82px;background:radial-gradient(ellipse at 84% 40%,#20393a 0,transparent 43%),linear-gradient(120deg,#10191c,#152326)}}
      .logo{{display:inline-flex;align-items:center;padding:10px 14px;border-radius:4px;background:#e4eee8}}
      .logo img{{display:block;width:254px;height:auto}}
      .eyebrow{{margin-top:96px;color:#a6e8ca;font-size:17px;font-weight:bold;letter-spacing:4px;text-transform:uppercase}}
      h1{{max-width:800px;margin:20px 0;font-size:62px;line-height:1.06;letter-spacing:-2px}}
      p{{max-width:760px;margin:0;color:#aebcba;font-size:25px;line-height:1.5}}
      .route{{position:absolute;right:90px;bottom:77px;color:#a6e8ca;font-size:18px;letter-spacing:2px}}
      .ring{{position:absolute;right:100px;top:95px;width:280px;height:280px;border:1px solid #52656a55;border-radius:50%}}
      .ring:before,.ring:after{{content:"";position:absolute;border:1px solid #52656a55;border-radius:50%}}
      .ring:before{{inset:38px}}.ring:after{{inset:82px}}
    </style><main><div class="ring"></div><div class="logo"><img src="data:image/svg+xml;base64,{encoded_logo}" alt="NEOSCONA"></div>
      <div class="eyebrow">Enterprise technology for essential operations</div><h1>Software for the work that keeps operations moving.</h1>
      <p>Maritime leads with NEOSCONA PMS. Automation is our second product family.</p><div class="route">NEOSCONA · MARITIME · AUTOMATION</div>
    </main></html>"""
    with sync_playwright() as playwright:
        for executable in (Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                           Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")):
            if executable.exists():
                browser = playwright.chromium.launch(headless=True, executable_path=str(executable))
                break
        else:
            browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.set_content(html)
        page.screenshot(path=str(OUTPUT))
        browser.close()
    print(f"Created {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
