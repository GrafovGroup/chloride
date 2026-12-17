#!/usr/bin/env python3
"""Build the bilingual public site using only this project and Python 3.9+."""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(file):
    return (HERE / file).read_text(encoding="utf-8")


def load(file):
    return json.loads(read(file))


def put(root, path, data):
    output = root / path.lstrip("/")
    if root not in output.resolve().parents or output.exists():
        raise ValueError(f"Invalid or duplicate destination {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data.encode("utf-8"))


def fill(template, **variables):
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda tag: variables[tag[1]], template)


def script_data(data):
    # An editor may add characters like < or </script> to a product or title.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def build(root):
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise ValueError(f"Choose a new or empty output directory. {root} is in use.")
    if root == HERE or any(folder in root.parents for folder in (HERE / "assets", HERE / "pages")):
        raise ValueError("Select an output outside the source assets and pages.")
    root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(HERE / "assets", root, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".DS_Store", "._*"))
    routes = load("routes.json")
    layout = read("templates/layout.html")
    languages = {}
    for lang in ("en", "fr"):
        languages[lang] = {
            name: read(f"templates/{name}.{lang}.html").strip()
            for name in ("header", "footer")
        }
        menu = load(f"content/navigation.{lang}.json")
        for group in menu["groups"]:
            for item in group["items"]:
                if item["href"] not in routes:
                    raise ValueError(f"Unbuilt menu link {item['href']}")
                widths = menu["widths"]
                if any(not (root / f"resized/{w}{item['image']}").is_file() for w in widths):
                    raise ValueError(f"Menu image missing {item['image']}")
        put(root, f"navigation.{lang}.js", "const navigation = " + script_data(menu) + ";\n")
    for file in ("interface.js", "forms.js", "adjustments.css"):
        put(root, file, read(file))
    for route, record in routes.items():
        folder = Path("pages", record["folder"])
        lang = record["language"]
        opposite = record["switch"]
        if opposite not in routes or routes[opposite]["language"] == lang:
            raise ValueError(f"Language switch for {route} is invalid: {opposite}")
        header = fill(languages[lang]["header"], SWITCH=html.escape(opposite, quote=True))
        schema = "\n".join('<script type="application/ld+json">' + script_data(block) + '</script>'
                           for block in load(folder / "structured.json"))
        page = fill(layout, LANG=lang, HEADER=header, FOOTER=languages[lang]["footer"],
                    HEAD=read(folder / "head.html").strip(), SCHEMA=schema,
                    BODY=read(folder / "body.html").strip())
        put(root, route.rstrip("/") + "/index.html", page)
    if (HERE / "templates/404.html").exists():
        put(root, "404.html", read("templates/404.html"))
    for entry in load("redirects.json"):
        if entry["target"].split("?", 1)[0] not in routes:
            raise ValueError(f"Redirect requires review {entry}")
    # Netlify-style hint. The supplied server uses redirects.json from this project.
    put(root, "_redirects", "".join(f"{r['path']}  {r['target']}  {r['status']}\n" for r in load("redirects.json")))
    print(f"Built {len(routes)} pages in {root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="Path to a new or empty directory")
    build(parser.parse_args().destination.resolve())
