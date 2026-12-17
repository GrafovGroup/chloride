#!/usr/bin/env python3
"""Regenerate an editable baseline from captured HTTP entities, without executing client bundles.

Requires Python 3.9+ and json5. Never write over an edited project. Provide a new directory.
This importer deliberately fails on changes to stream framing or shared templates.
"""
import argparse
import collections
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import json5

ROOT = Path(__file__).resolve().parents[1]
LANG = ("en", "fr")
ORIGIN = "https://chloride.ca"
WIDTHS = [32, 48, 64, 96, 128, 256, 384, 640, 750, 828, 1080, 1200, 1920, 2048, 3840]
SCRIPT = re.compile(r"<script\b[^>]*>.*?</script>", re.S)
SCHEMA = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
COMMENTS = re.compile(r"<!--.*?-->", re.S)
IMAGE = re.compile(r"/_next/image\?url=[a-zA-Z0-9._%~-]+(?:&amp;|&)w=\d+(?:&amp;|&)q=\d+")
PRELOAD_JS = re.compile(r'<link [^>]*as="script"[^>]*>')
SWITCH = re.compile(r'<a [^>]*aria-label="(?:Switch to French|Passer à l’anglais)"[^>]*href="([^"]+)"')


def read(file):
    return file.read_text(encoding="utf-8")


def put(root, path, contents):
    dest = root / path
    if root not in dest.resolve().parents:
        raise ValueError(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as f:
        f.write((contents.rstrip() + "\n").encode("utf-8"))


def dump(root, path, data):
    put(root, path, json.dumps(data, ensure_ascii=False, indent=2))


def local_variant(url):
    query = parse_qs(urlsplit(url).query)
    if query["q"] != ["75"] or not query["url"][0].startswith("/images/"):
        raise ValueError(url)
    return f"/resized/{int(query['w'][0])}{query['url'][0]}"


def rewrite(text):
    converted = IMAGE.sub(lambda match: local_variant(html.unescape(match[0])), text)
    if "/_next/image?" in converted or "<script" in converted:
        raise ValueError("Unexpected executable markup or image route")
    return converted


def clean(text):
    return PRELOAD_JS.sub("", COMMENTS.sub("", SCRIPT.sub("", text)))


def extract_page(source):
    original_head, _, body = source.partition("</head>")
    html_tag, head = original_head.split("<head>")
    lang = re.search(r'lang="(en|fr)-CA"', html_tag)[1]
    header = body[body.index('<a href="#main-content"'):body.index("<main")]
    switch = SWITCH.search(header)[1]
    header = header.replace(f'href="{switch}"', 'href="{{SWITCH}}"')
    if header.count("{{SWITCH}}") != 2:
        raise ValueError("Unexpected header translation links")
    footer = body[body.index("<footer"):].split("<script", 1)[0]
    main = body.split('<main id="main-content">', 1)[1].split("</main>", 1)[0]
    if 'id="B:0"' in main:
        main = body.split('<div hidden id="S:0">', 1)[1].split("</div><script>$RB=", 1)[0]
    data = [json.loads(block) for block in SCHEMA.findall(main)]
    if not data or len(data) != len(SCHEMA.findall(source)):
        raise ValueError("Unexpected JSON-LD framing")
    main = rewrite(COMMENTS.sub("", SCHEMA.sub("", main)))
    head = rewrite(clean(head).replace('<meta name="next-size-adjust" content=""/>', ''))
    common = re.findall(r'<(?:meta charSet|meta name="viewport"|link [^>]*as="font"|link rel="stylesheet")[^>]*>', head)
    for line in common:
        head = head.replace(line, "")
    skeleton = html_tag.replace(lang + "-CA", "{{LANG}}-CA") + "\n<head>\n" + "\n".join(common)
    return (lang, switch, skeleton, rewrite(COMMENTS.sub("", header)), rewrite(COMMENTS.sub("", footer)),
            head.replace("><", ">\n<"), main, data)


def block_breaks(text):
    # Preserve text and whitespace inside inline tags.
    return re.sub(r'(?<=>)(?=<(?:/?(?:article|section|header|footer|nav|ul|ol|table|tbody|thead|tr|form)|h[1-6]|li|p|div)\b)', "\n", text)


def import_pages(output):
    routes = {}
    templates = collections.defaultdict(set)
    for page in sorted((ROOT / "site").rglob("index.html")):
        relative = page.parent.relative_to(ROOT / "site").as_posix()
        path = "/" if relative == "." else "/" + relative
        lang, switch, top, header, footer, head, main, data = extract_page(read(page))
        templates["layout"].add(top)
        templates["header." + lang].add(header)
        templates["footer." + lang].add(footer)
        leaf = path.lstrip("/")
        if lang == "fr":
            leaf = leaf[2:].lstrip("/")
        folder = lang + "/" + (leaf or "_home")
        routes[path] = {"language": lang, "folder": folder, "switch": switch}
        put(output, f"pages/{folder}/head.html", head)
        put(output, f"pages/{folder}/body.html", block_breaks(main))
        dump(output, f"pages/{folder}/structured.json", data)
    dump(output, "routes.json", dict(sorted(routes.items())))
    for name, candidates in templates.items():
        if len(candidates) != 1:
            raise ValueError(f"Inconsistent template {name}: {len(candidates)} variations")
        value = next(iter(candidates))
        if name == "layout":
            value += '\n' + read(ROOT / "project/templates/layout-suffix.html")
        else:
            value = block_breaks(value)
        put(output, f"templates/{name}.html", value)
    return routes


def navigation(output):
    # Decode bounded literal ranges from the public site data chunk. Do not evaluate JS.
    bundle = read(ROOT / "site/_next/static/chunks/09nto0gkbm7no.js")

    def literal(start, end):
        return json5.loads(bundle.split(start, 1)[1].split(end, 1)[0])

    ui = literal("var a=", ",t=[")
    products = literal(",t=", ",r=[")
    applications = literal(",r=", ",s=[")
    industries = literal(",s=", ",i={")
    for item, slug in zip(industries, literal("var u=", ";s.forEach")):
        item["slug"] = slug
    guides = literal("var m=", ",h={")
    paths = literal(";let v=", ",b={")
    translations = literal(",b=", ",y=Object")
    groups = [
        ("products", "product", products, literal(",C=", ",k="), 3),
        ("applications", "application", applications, literal(",k=", ",x="), 2),
        ("industries", "industry", industries, literal(",x=", ",L="), 3),
        ("guides", "guide", guides, literal(",L=", ";e.s("), 2)
    ]
    for lang in LANG:
        label = ui[lang]
        cfg = {"quote": paths["quote"][lang], "quoteLabel": label["quote"], "widths": WIDTHS,
               "viewAll": "View all" if lang == "en" else "Tout voir", "groups": []}
        suffix = lang.title()
        for key, route, items, images, cols in groups:
            hub = paths[key][lang]
            group = dict(key=key, hub=hub, label=label["nav"].get(key, key.title()), columns=cols, items=[])
            for item in items:
                slug = item["slug"]
                url = hub + "/" + (slug if lang == "en" else translations[route].get(slug, slug))
                img = images[slug]
                entry = {"href": url, "name": item.get("name" + suffix) or item["title" + suffix],
                         "image": img["src"], "alt": img["alt" + suffix]}
                if key == "products":
                    entry.update(slug=slug, sub=item["formula"],
                                 spec=label["lowestTemp"] + " " + item["melt"] + " · " + item["forms" + suffix])
                elif key == "applications":
                    entry["sub"] = item["tag" + suffix]
                elif key == "guides":
                    entry["sub"] = item["blurb" + suffix]
                group["items"].append(entry)
            cfg["groups"].append(group)
        dump(output, f"content/navigation.{lang}.json", cfg)


def import_material(output):
    redirects = []
    rows = [json.loads(line) for line in read(ROOT / "archive/responses.jsonl").splitlines()]
    requested = {r["url"] for r in rows if urlsplit(r["url"]).path == "/_next/image"
                 and r["url"].startswith(ORIGIN + "/") and r["status"] == 200}
    negotiated = [json.loads(line) for line in read(ROOT / "archive/webp.jsonl").splitlines()]
    if requested != {r["url"] for r in negotiated if r["status"] == 200 and r["mime"] == "image/webp"}:
        raise ValueError("Primary WebP and JPEG inventories must agree")
    for row in rows + negotiated:
        url = urlsplit(row["url"])
        if url.scheme != "https" or url.netloc != "chloride.ca":
            continue
        if row.get("redirect") and row["redirect"].startswith(ORIGIN + "/"):
            if url.query:
                raise ValueError(row["url"])
            redirects.append({"path": url.path, "status": row["status"], "target": row["redirect"][len(ORIGIN):]})
        if row["url"] == ORIGIN + "/404":
            put(output, "templates/404.html", clean(read(ROOT / row["path"])))
        if row["status"] != 200 or row["mime"] == "text/html":
            continue
        src = ROOT / row["path"]
        if url.path == "/_next/image":
            if row["mime"] != "image/webp":
                continue
            path = local_variant(row["url"])
        elif row["path"].startswith("site/") and src.suffix not in (".js", ".map"):
            path = url.path
        else:
            continue
        dest = output / "assets" / path.lstrip("/")
        if output / "assets" not in dest.resolve().parents or dest.exists() or not src.is_file() or src.is_symlink():
            raise ValueError(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    dump(output, "redirects.json", redirects)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New project folder")
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    routes = import_pages(output)
    navigation(output)
    import_material(output)
    for filename in ("templates/layout-suffix.html", "README.md", "FORMS.md", "build.py", "serve.py",
                     "interface.js", "adjustments.css", "forms.js"):
        shutil.copyfile(ROOT / "project" / filename, output / filename)
    print(f"Imported {len(routes)} pages into {output}")


if __name__ == "__main__":
    main()
