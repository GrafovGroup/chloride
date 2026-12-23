"""Audit the redesigned tree against the preserved canonical and content inventory."""

import json
from collections import Counter
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from lxml import html

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "project"
ROUTES = json.loads((BASE / "routes.json").read_text())
URL = "https://chloride.ca"


def verify(out, production):
    paths = {
        urlsplit(n.text).path or "/"
        for n in ElementTree.parse(out / "sitemap.xml").findall("./{*}url/{*}loc")
    }
    assert paths == set(ROUTES)
    for file in ["sitemap.xml", "robots.txt", "llms.txt", "manifest.webmanifest"]:
        assert (out / file).read_bytes() == (BASE / "assets" / file).read_bytes(), file
    counters = Counter()
    ids, links, files, headings, titles, graph = {}, [], set(), set(), set(), {}
    presets = set()

    def resource(url):
        parts = urlsplit(url)
        assert not parts.netloc and parts.path.startswith("/"), url
        files.add(parts.path[1:])

    for path, record in ROUTES.items():
        main = out / path.lstrip("/") / "index.html"
        doc = html.fromstring(main.read_text())
        number = doc.xpath('//header//a[starts-with(@href, "tel:")]')
        assert len(number) == 1 and not number[0].xpath('ancestor::nav[@id="site-nav"]'), path
        label = "1-833-40-CHLOR (24567)"
        calls = doc.xpath('//a[starts-with(@href, "tel:")]')
        assert len(calls) == doc.find("body").text_content().count("1-833-40-CHLOR"), path
        assert all(a.text_content().strip() == label and a.get("href") == "tel:18334024567" for a in calls), path
        assert doc.xpath('//footer//a[@href="tel:18334024567"]'), path
        headings.add(doc.xpath("string(//h1)"))
        titles.add(doc.findtext(".//title"))
        old = html.fromstring((ROOT / "export" / path.lstrip("/") / "index.html").read_text())
        assert len(doc.xpath("//h1")) == 1 and doc.get("lang") == old.get("lang"), path

        def head(page):
            return {
                (el.get("name") or el.get("property")): el.get("content")
                for el in page.xpath("//meta[@name or @property]")
            }

        meta, was = head(doc), head(old)
        quote = path in ("/contact", "/fr/contact", "/request-a-quote", "/fr/demander-une-soumission")
        for key in was:
            if key == "viewport" and meta[key].replace(" ", "") == was[key].replace(" ", ""):
                continue
            if quote and key.endswith("description"):
                continue
            assert meta[key] == was[key].replace(" | Chloride.ca | Chloride.ca", " | Chloride.ca"), (
                path,
                key,
            )
        assert doc.findtext(".//title") == old.findtext(".//title").replace(
            " | Chloride.ca | Chloride.ca", " | Chloride.ca"
        ), path
        for rel in ["canonical", "alternate"]:

            def urls(page):
                return [
                    (n.get("href"), n.get("hreflang")) for n in page.xpath('//link[@rel="' + rel + '"]')
                ]

            assert urls(doc) == urls(old) and urls(doc), (path, rel)
        assert doc.xpath("//*[@data-switch]/@href") == [record["switch"]] * 2, path
        id_list = doc.xpath("//@id")
        ids[path] = set(id_list)
        assert len(id_list) == len(ids[path]), path
        graph[path] = set()
        for a in doc.xpath("//a"):
            url = a.get("href")
            assert url, (path, a.text_content())
            assert a.text_content().strip() or a.get("aria-label"), (path, url)
            if url.startswith(("mailto:", "tel:")):
                continue
            parsed = urlsplit(urljoin(URL + path, url))
            assert parsed.netloc == "chloride.ca" and parsed.path in paths, (path, url)
            graph[path].add(parsed.path)
            links.append((path, parsed.path, parsed.fragment))
            if parsed.query:
                presets.add(parsed.path + "?" + parsed.query)
        for original in old.xpath("//main//a/@href"):
            if not original.startswith("/"):
                continue
            assert urlsplit(original).path in graph[path], (path, original)
        for url in doc.xpath('//@src|//link[not(@rel="canonical" or @rel="alternate")]/@href'):
            resource(url)
        for candidates in doc.xpath("//@srcset"):
            for src in candidates.split(","):
                resource(src.strip().split()[0])
        assert not doc.xpath("//img[not(@alt)]"), path
        counters["pages"] += 1
        counters["images"] += len(doc.xpath("//main//img"))
        counters["tables"] += len(doc.xpath("//article//table"))
        counters["rows"] += len(doc.xpath("//article//table//tr"))
        questions = []
        schema = [json.loads(n.text) for n in doc.xpath('//script[@type="application/ld+json"]')]
        old_types = Counter(
            json.loads(n.text)["@type"] for n in old.xpath('//script[@type="application/ld+json"]')
        )
        if old_types["BreadcrumbList"] > 1:
            old_types["BreadcrumbList"] = 1
        assert old_types == Counter(n["@type"] for n in schema), path
        for data in schema:
            counters["schema"] += 1
            if data["@type"] == "FAQPage":
                questions = [(q["name"], q["acceptedAnswer"]["text"]) for q in data["mainEntity"]]
            if data["@type"] == "Product":
                assert doc.xpath('//main//a[@href="#faq"]') and not doc.xpath(
                    '//main//a[normalize-space()="FAQ" and contains(@href,"contact")]'
                ), path
                counters["product_faqs"] += 1
        visible = [
            (el.find("summary").text_content(), el.find("p").text_content())
            for el in doc.xpath('//*[@id="faq"]//details')
        ]
        assert questions == visible, path
        counters["faqs"] += len(visible)
        for f in doc.xpath("//form"):
            counters["forms"] += 1
            assert f.get("method") == "POST"
            assert f.get("action") == (
                "https://formspree.io/f/xwlbwrzy" if production else "#" + f.get("data-kind") + "-form"
            )
            for ctrl in f.xpath("//*[@data-fs-field]"):
                assert (
                    doc.xpath("//label[@for=$id]", id=ctrl.get("id"))
                    and ctrl.get("aria-describedby") in ids[path]
                )
        if not production:
            assert "formspree.io" not in main.read_text() and "form-action 'none'" in main.read_text()
    for src, dest, frag in links:
        if frag:
            assert frag in ids[dest], (src, dest, frag)
    counters["internal_links"] = len(links)
    counters["fragments"] = sum(bool(frag) for _, _, frag in links)
    for item in re.findall(r'url\([\'"]?([^\'")]+)', (out / "style.css").read_text()):
        resource(item)
    for f in files:
        assert (out / f).is_file() and (out / f).stat().st_size, out / f
    counters["resources"] = len(files)
    assert len(headings) == len(titles) == len(paths) == 178
    for home in ["/", "/fr"]:
        two = {u for p in graph[home] for u in graph[p]}
        lang = ROUTES[home]["language"]
        missing = [p for p in paths if ROUTES[p]["language"] == lang and p not in two]
        assert not missing, (home, missing)
    rules = json.loads((BASE / "redirects.json").read_text())
    assert (out / "_redirects").read_text().splitlines() == [
        f"{r['path']}  {r['target']}  {r['status']}" for r in rules
    ]
    for r in rules:
        assert r["target"] in paths and r["status"] == 308
    counters["redirects"] = len(rules)
    counters["quote_choices"] = len(presets)
    assert len(presets) == 12 and counters["forms"] == 4 and counters["faqs"] == 424
    assert counters["tables"] == 20 and counters["rows"] == 82 and counters["product_faqs"] == 12
    assert (
        "noindex" in (out / "404.html").read_text()
        and "Page introuvable" in (out / "fr/404.html").read_text()
    )
    print(json.dumps(counters, indent=2))


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--production" in sys.argv)
