#!/usr/bin/env python3
"""Build a private preview by default. No network or third-party Python packages."""
import argparse
import json
from pathlib import Path
import re
import shutil
from views import Site

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "project"


def read_json(file):
    return json.loads(file.read_text(encoding="utf-8"))


def schema(folder, page, fr):
    records = read_json(folder / "structured.json")
    # Keep the trail whose labels correspond to the visible navigation.
    last_trail = next((x for x in reversed(records) if x["@type"] == "BreadcrumbList"), None)
    if last_trail:
        records = [x for x in records if x["@type"] != "BreadcrumbList" or x is last_trail]
    for block in records:
        kind = block["@type"]
        if kind == "FAQPage":
            block["mainEntity"] = [
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {"@type": "Answer", "text": answer},
                }
                for question, answer in page["faq"]
            ]
        if kind in ("Product", "Article"):
            block["image"] = "https://chloride.ca" + page["image"]
        if kind == "Product":
            block["description"] = re.sub("<[^>]+>", "", page["sections"][0]["body"][0])
            # Keep quote-based sales explicit. Do not advertise unverified stock.
            block.pop("offers", None)
        if kind == "Article":
            block["headline"] = page["heading"]
        if fr and folder.name == "_home":
            if kind == "Organization":
                block["description"] = (
                    "Fournisseur canadien de chlorures en vrac et en sacs pour le déglaçage, les abat-poussière et le traitement des eaux."
                )
            if kind == "Service":
                block.update(
                    serviceType="Approvisionnement en chlorures",
                    description="Livraison de chlorures de calcium, de magnésium, de sodium et de potassium au Canada.",
                )
    return "\n".join(
        '<script type="application/ld+json">'
        + json.dumps(block, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
        + "</script>"
        for block in records
    )


def build(out, production=False):
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Choose a new or empty output directory.")
    if any(
        x == out or x in out.parents for x in (BASE, HERE / "public", HERE / "content", HERE / "vendor")
    ):
        raise ValueError("Keep generated files separate from source.")
    ignore = shutil.ignore_patterns(".DS_Store", "._*")
    shutil.copytree(BASE / "assets", out, dirs_exist_ok=True, ignore=ignore)
    shutil.copytree(HERE / "public", out, dirs_exist_ok=True, ignore=ignore)
    if production:
        shutil.copytree(HERE / "vendor", out / "vendor", ignore=ignore)
    routes = read_json(BASE / "routes.json")
    pages = {}
    for route, rec in routes.items():
        pair = rec["switch"]
        assert routes[pair]["switch"] == route
        key = route if rec["language"] == "en" else pair
        filename = (key.lstrip("/") or "home") + ".json"
        pages[route] = read_json(HERE / "content" / rec["language"] / filename)
    for route, rec in routes.items():
        site = Site(route, routes, pages, production)
        f = BASE / "pages" / rec["folder"]
        meta = (f / "head.html").read_text(encoding="utf-8")
        meta = re.sub('<link rel="preload".*?/>', "", meta).strip()
        meta = meta.replace(" | Chloride.ca | Chloride.ca", " | Chloride.ca")
        if site.form:
            meta = re.sub(
                r'(<meta (?:name|property)="(?:og:|twitter:)?description" content=")[^"]+',
                lambda m: m[1] + site.page["intro"].replace(chr(34), "&quot;"),
                meta,
            )
        ld = schema(f, pages[route], site.fr)
        file = out / route[1:] / "index.html"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(site.document(meta, ld), encoding="utf-8")
    for lang, route in [("en", "/"), ("fr", "/fr")]:
        fallback = Site(route, routes, pages, production)
        (out / ("404.html" if lang == "en" else "fr/404.html")).write_text(
            fallback.error_page(), encoding="utf-8"
        )
    rules = read_json(BASE / "redirects.json")
    (out / "_redirects").write_text("".join(f"{r['path']}  {r['target']}  {r['status']}\n" for r in rules))
    print(
        f"Built {len(pages)} pages in {out}. Form delivery: " + ("Formspree" if production else "blocked")
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--production",
        action="store_true",
        help="Enable Formspree in the generated files. Does not deploy.",
    )
    args = parser.parse_args()
    build(args.destination.resolve(), args.production)
