"""Read-only comparison against a staged WHC origin or the public site.

Run after building redesign/release. No submissions, cookies or automatic redirects.
An explicit origin address keeps SNI and the Host header set to the public domain.
Pass --ca only for a staging certificate that is known to belong to the new host.
"""

import argparse
import hashlib
import http.client
import json
from pathlib import Path
import socket
import ssl
import time

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "redesign/release"
HOST = "chloride.ca"
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--ip")
p.add_argument("--ca")
p.add_argument("--full", action="store_true", help="Include all assets and image requests")
p.add_argument("--smoke", action="store_true", help="Only representative journeys")
args = p.parse_args()
if args.ca and not args.ip:
    p.error("Staging certificates require --ip")
ctx = ssl.create_default_context(cafile=args.ca)
conns = {}
counts = {}
errors = []


def check(category, path, expected, file=None, location=None, www=False, http=False):
    domain = "www." + HOST if www else HOST
    key = domain, http
    if key not in conns:
        c = http_client(domain, http)
        if args.ip:
            c._create_connection = lambda addr, *a, **kw: socket.create_connection(
                (args.ip, addr[1]), *a, **kw
            )
        conns[key] = c
    c = conns[key]
    for attempt in range(3):
        try:
            c.request("GET", path, headers={"User-Agent": "Chloride.ca/1.0 (owner release check)"})
            r = c.getresponse()
            body = r.read()
            if r.status == 429:
                raise SystemExit("Rate limited, stopping")
            if r.status in (502, 503, 504) and attempt < 2:
                time.sleep(3)
                continue
            break
        except ssl.SSLCertVerificationError:
            raise
        except (OSError, http.client.HTTPException):
            c.close()
            if attempt == 2:
                raise
            time.sleep(1)
    issues = []
    if r.status != expected:
        issues.append(str(r.status))
    if file and body != (SITE / file).read_bytes():
        issues.append("different bytes " + hashlib.sha256(body).hexdigest()[:12])
    if file and file.endswith(".webp") and r.getheader("Content-Type") != "image/webp":
        issues.append("WebP type")
    if location and r.getheader("Location") != "https://" + HOST + location:
        issues.append("unexpected redirect " + str(r.getheader("Location")))
    if r.getheader("X-Robots-Tag") and expected == 200:
        issues.append("unexpected robots header")
    if issues:
        errors.append([category, domain, path, issues])
        if len(errors) <= 12:
            print(errors[-1], flush=True)
    else:
        counts[category] = counts.get(category, 0) + 1
    time.sleep(0.055)


def http_client(domain, plain):
    if plain:
        return http.client.HTTPConnection(domain, timeout=15)
    return http.client.HTTPSConnection(domain, timeout=15, context=ctx)


if __name__ == "__main__":
    routes = json.loads((ROOT / "project/routes.json").read_text())
    for path, rec in routes.items():
        if args.smoke and path not in (
            "/",
            "/fr",
            "/products/calcium-chloride",
            "/fr/produits/chlorure-de-calcium",
            "/contact",
            "/fr/contact",
            "/request-a-quote",
            routes["/request-a-quote"]["switch"],
        ):
            continue
        check("pages", path, 200, (path[1:] + "/index.html").lstrip("/"))
        if path != "/":
            check("redirects", path + "/?ref=check", 308, location=path + "?ref=check")
    print(counts, flush=True)
    for www, plain in [(False, True), (True, False), (True, True)]:
        check("canonical", "/fr?test=1", 301, location="/fr?test=1", www=www, http=plain)
    for code in ("", "fr/"):
        for suffix in ("page-absente", "404.html", "404"):
            check("errors", "/" + code + suffix, 404, code + "404.html")
    for i in range(5):
        check("French entry", "/fr?check=" + str(i), 200, "fr/index.html")
        check("French entry", "/fr/", 308, location="/fr")
    check("quotes", "/request-a-quote?product=calcium-chloride", 200, "request-a-quote/index.html")
    for f in sorted(SITE.rglob("*")):
        if not f.is_file() or f.suffix == ".html" or f.name == "_redirects":
            continue
        rel = f.relative_to(SITE).as_posix()
        if not args.full and "/" in rel and not rel.startswith(("media/", "vendor/")):
            continue
        check("assets", "/" + rel, 200, rel)
    print(counts, flush=True)
    images = (ROOT / "redesign/verification/legacy-images.tsv").read_text().splitlines()
    for row in images if args.full else images[::149]:
        url, f = row.split("\t")
        check("image queries", url, 200, f[1:])
    for c in conns.values():
        c.close()
    print(
        json.dumps({"passed": counts, "failed": len(errors), "details": errors}, ensure_ascii=False),
        flush=True,
    )
    raise SystemExit(bool(errors))
