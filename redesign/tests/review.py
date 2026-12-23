"""Record the major flows and compare them with the original homepage at the same sizes."""

import json
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright

DIR = Path(__file__).resolve().parents[1]
ROOT = DIR.parent
dest = DIR / "review"
dest.mkdir(exist_ok=True)
port = int(sys.argv[1])
origin = "http://127.0.0.1:" + str(port)
routes = json.loads((ROOT / "project/routes.json").read_text())
screens = []
journeys = {
    "home": "/",
    "products": "/products",
    "calcium": "/products/calcium-chloride",
    "delivery": "/service-areas",
    "city": "/cities/toronto",
    "guide": "/guides/cacl2-vs-mgcl2",
    "quote": "/request-a-quote",
    "contact": "/contact",
}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    for lang in ("en", "fr"):
        for size, width, height in [("desktop", 1440, 1000), ("mobile", 390, 844)]:
            files = []
            page = b.new_page(
                viewport={"width": width, "height": height},
                has_touch=size == "mobile",
                reduced_motion="reduce",
            )
            page.route(
                "**/*",
                lambda r: (
                    r.continue_()
                    if r.request.method == "GET" and r.request.url.startswith(origin + "/")
                    else r.abort()
                ),
            )
            original = f"home-{lang}-{size}.webp"
            shutil.copyfile(ROOT / "reference/images" / original, dest / ("old-" + original))
            for name, en in journeys.items():
                path = en if lang == "en" else routes[en]["switch"]
                page.goto(origin + path)
                page.evaluate("document.fonts.ready")
                page.evaluate(
                    """async()=>{for(const im of document.querySelectorAll('main img')) im.loading='eager';await Promise.all(Array.from(document.querySelectorAll('main img'),img=>img.decode()))}"""
                )
                page.wait_for_timeout(60)
                picture = f"{name}-{lang}-{size}.jpg"
                page.screenshot(path=dest / picture, full_page=True, quality=90)
                if name == "home":
                    page.screenshot(path=dest / ("first-" + picture), quality=92)
                files.append((name, path, picture))
            screens.append((size, lang, width, height, files))
            page.close()
    # A 1440 CSS pixel desktop at 200% zoom has 720 CSS pixels of available layout width.
    zoom = 0
    for lang in ["en", "fr"]:
        page = b.new_page(viewport={"width": 720, "height": 450}, device_scale_factor=2)
        for en in journeys.values():
            page.goto(origin + (en if lang == "en" else routes[en]["switch"]))
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), en
            zoom += 1
        page.close()
        ctx = b.new_context(java_script_enabled=False, viewport={"width": 360, "height": 760})
        page = ctx.new_page()
        page.goto(origin + ("/" if lang == "en" else "/fr"))
        assert page.locator(".simple-nav a").count() == 6 and page.locator(".cards .card").count() == 6
        assert page.locator(".simple-nav a").first.is_visible()
        page.locator("#faq summary").first.click()
        assert page.locator("#faq details p").first.is_visible()
        ctx.close()
    print("Zoom-equivalent checks", zoom, "No-JS language paths", 2)
    b.close()
page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chloride.ca | Design review</title><style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui;color:#11253a;background:#f2f5f8;margin:0}main{margin:auto;max-width:1700px;padding:28px 4vw 100px}
h1{font-size:clamp(32px,4vw,58px);letter-spacing:-.055em;margin:0}h2{margin-top:50px;letter-spacing:-.035em}
a{color:#123e61;font-weight:600;text-underline-offset:4px}nav,.links{display:flex;flex-wrap:wrap;gap:12px 20px}
nav a{display:inline-block;padding:11px 16px;text-decoration:none;background:#0c1e32;color:white;border-radius:7px}
section{scroll-margin-top:12px}.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2vw;margin-bottom:23px}
.mobile .pair{max-width:846px}img{width:100%;object-fit:cover;object-position:top;box-shadow:0 2px 14px #09213b16;display:block;margin-top:8px}
.pair a{text-decoration:none}.pair a:hover img{outline:3px solid #f6ab1e}p{max-width:66ch}
@media(max-width:710px){.desktop .pair{grid-template-columns:1fr;gap:18px}}
</style></head><body><main><h1>Chloride.ca</h1>
<p>Compare the first screen at the same width. Select an image for the full page. These screenshots work offline and cannot send a request.</p><nav>"""
for size, lang, *_ in screens:
    page += f'<a href="#{lang}-{size}">{lang.upper()} · {size}</a>'
page += "</nav>"
for size, lang, width, height, files in screens:
    page += f'<section class="{size}" id="{lang}-{size}"><h2>{lang.upper()} · {size} · {width} × {height}</h2><div class="pair">'
    for label, file in [("Original", f"old-home-{lang}-{size}.webp"), ("Redesign", files[0][2])]:
        page += f'<a href="{file}">{label}<img src="{file}" alt="Chloride.ca {label.lower()} {lang} {size}" style="aspect-ratio:{width}/{height}" loading="lazy"></a>'
    page += '</div><div class="links">'
    for name, url, file in files[1:]:
        page += f'<a href="{file}">{url}</a>'
    page += "</div></section>"
(dest / "index.html").write_text(page + "</main></body></html>\n")
