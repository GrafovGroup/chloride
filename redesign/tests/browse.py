"""Test every public URL at desktop and phone sizes, using a local preview only."""

from pathlib import Path
from urllib.parse import urlsplit
from http.client import HTTPConnection
import argparse
import json
import time
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ROUTES = json.loads((ROOT / "project/routes.json").read_text())
MEASURE = """async () => {
  const problems = [], width=innerWidth;
  await document.fonts.ready;
  const imgs = Array.from(document.querySelectorAll('main img'));
  await Promise.all(imgs.map(async image=>{
    image.loading='eager';
    // A viewport change can cancel decoding while the browser selects a larger srcset candidate.
    for(let i=0;i<3;i++) {
      try {await image.decode(); return} catch {await new Promise(r=>requestAnimationFrame(r))}
    }
    problems.push('image '+image.currentSrc);
  }));
  if (!document.fonts.check('700 30px Archivo') || !document.fonts.check('400 16px Plex')) problems.push('fonts');
  if (document.documentElement.scrollWidth > width+1) problems.push('overflow '+document.documentElement.scrollWidth);
  for (const el of document.querySelectorAll('.mast,.mast .gold,h1,h2,h3,.filters,footer,.buttons a,.sheet,.card-body,.benefits a,.nav-main,article p,.field label')) {
    const rect=el.getBoundingClientRect();
    if (!rect.width) continue;
    if (rect.left < -1 || rect.right>width+1 || (el.scrollWidth>el.clientWidth+2 && el.clientWidth)) {
      problems.push(el.tagName+' '+el.className+' '+el.textContent.trim().slice(0,30)+' '+el.scrollWidth+'/'+el.clientWidth);
    }
  }
  if (document.querySelector('.mast').offsetHeight>parseInt(getComputedStyle(document.documentElement).getPropertyValue('--bar'))+1) problems.push('header too tall');
  const call = document.querySelector('.mast .call');
  const box = call?.getBoundingClientRect();
  const menuPeer = document.querySelector(width >= 1200 ? '.nav-main' : '.mast-contact .language');
  const sameType = (a,b) => ['fontSize','fontWeight','fontFamily','color'].every(
    key => getComputedStyle(a)[key] === getComputedStyle(b)[key]
  );
  if (!call || !sameType(call,menuPeer) || getComputedStyle(call).backgroundColor !== 'rgba(0, 0, 0, 0)') {
    problems.push('phone styling differs from navigation');
  }
  if (!box || box.height < 38 || box.left < 0 || box.right > width ||
      !call.contains(document.elementFromPoint(box.x + box.width/2, box.y + box.height/2))) {
    problems.push('header phone link hidden or obstructed');
  }
  const digits = call?.querySelector('.call-digits')?.getBoundingClientRect();
  if (!digits || digits.height < 12 || digits.left < box.left - 1 || digits.right > box.right + 1 ||
      digits.bottom > box.bottom + 1 ||
      !call.contains(document.elementFromPoint(digits.x + digits.width/2, digits.y + digits.height/2))) {
    problems.push('numeric phone number clipped or obstructed');
  }
  if (document.querySelector('.mast .gold').offsetHeight > 50) problems.push('wrapped header quote button');
  if (document.querySelector('h1').offsetWidth < 1) problems.push('missing h1');
  const faqs = document.querySelectorAll('#faq details');
  for (const el of faqs) {
    el.querySelector('summary').click();
    if (!el.open) problems.push('FAQ failed');
    el.open=false;
  }
  for (const a of document.querySelectorAll('a[href^="tel:"]')) {
    const suffix = a.querySelector('.call-digits');
    if (suffix && !sameType(suffix,suffix.parentElement)) problems.push('inconsistent phone typography');
    const panel = a.closest('details');
    if (panel) panel.open = true;
    const r = a.getBoundingClientRect(), parent = a.parentElement.getBoundingClientRect();
    if (a.textContent.trim() !== '1-833-40-CHLOR (24567)' || a.getAttribute('href') !== 'tel:18334024567' ||
        !r.width || a.getClientRects().length !== 1 || r.left < parent.left - 1 || r.right > parent.right + 1) {
      problems.push('phone link layout or label: ' + a.parentElement.tagName + '.' + a.parentElement.className);
    }
    if (panel) panel.open = false;
  }
  return {problems,faqs:faqs.length,images:imgs.length};
}"""


def check_http(port):
    conn = HTTPConnection("127.0.0.1", port, timeout=20)

    def get(url, status):
        conn.request("GET", url)
        r = conn.getresponse()
        body = r.read()
        assert r.status == status, (r.status, url)
        if status in (200, 404):
            assert "noindex" in r.getheader("X-Robots-Tag", "")
        return r, body

    for r in json.loads((ROOT / "project/redirects.json").read_text()):
        res, _ = get(r["path"] + "?test=1", 308)
        assert res.getheader("Location") == r["target"] + "?test=1"
    for row in (ROOT / "archive/responses.jsonl").read_text().splitlines():
        obj = json.loads(row)
        if obj["status"] == 404:
            path = urlsplit(obj["url"]).path
            _, html = get(path, 404)
            assert ("Page introuvable" if path.startswith("/fr/") else "Page not found") in html.decode()
    conn.close()


def test(port, engine, report, quick=False):
    issues = []
    total = dict(renders=0, faqs=0, images=0, width_checks=0)
    check_http(port)
    start = time.time()
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.webkit.launch() if engine == "webkit" else pw.chromium.launch(channel="chrome")
        for width, height in [(1440, 1000), (390, 844)]:
            ctx = browser.new_context(
                viewport=dict(width=width, height=height),
                has_touch=width < 500,
                service_workers="block",
                reduced_motion="reduce",
            )

            def allow(route):
                req = route.request
                if req.url.startswith(base + "/") and req.method == "GET":
                    return route.continue_()
                issues.append(("unexpected external request", req.method, req.url.split("?")[0]))
                route.abort()

            ctx.route("**/*", allow)
            page = ctx.new_page()
            page.set_default_timeout(6000)
            page.on("pageerror", lambda error: issues.append([url, "error", str(error)[:180]]))
            page.on(
                "console",
                lambda m: issues.append([url, "console", m.text[:180]]) if m.type == "error" else None,
            )
            page.on(
                "response",
                lambda r: issues.append([url, "HTTP", r.status, r.url]) if r.status >= 400 else None,
            )
            page.on(
                "requestfailed",
                lambda req: (
                    issues.append([url, "failed", req.url])
                    if "ERR_ABORTED" not in str(req.failure)
                    else None
                ),
            )
            routes = list(ROUTES)
            if quick:
                routes = [r for r in routes if "cities/" not in r and "villes/" not in r] + [
                    "/cities/toronto",
                    "/fr/villes/toronto",
                ]
            for product in sorted((ROOT / "redesign/content/en/products").glob("*.json")):
                routes.extend(
                    q + "?product=" + product.stem + "#quote-form"
                    for q in ("/request-a-quote", ROUTES["/request-a-quote"]["switch"])
                )
            for url in routes:
                res = page.goto(base + url, wait_until="domcontentloaded")
                assert res.status == 200, (url, res.status)
                data = page.evaluate(MEASURE)
                if data["problems"]:
                    issues.append([url, width, data["problems"]])
                for key in ("images", "faqs"):
                    total[key] += data[key]
                total["renders"] += 1
                if "?" in url:
                    assert (
                        page.eval_on_selector("#quote-product", "s=>s.selectedOptions[0].dataset.slug")
                        == url.split("=")[1].split("#")[0]
                    ), url
            print(width, total, "issues", len(issues), flush=True)
            if width == 390:
                for url in [
                    "/",
                    "/fr",
                    "/products",
                    "/fr/produits",
                    "/fr/demander-une-soumission",
                    "/fr/produits/chlorure-de-magnesium",
                    "/applications/de-icing",
                    "/fr/villes/charlottetown",
                    "/faq",
                    "/fr/faq",
                    "/contact",
                    "/fr/contact",
                    "/privacy",
                    ROUTES["/terms"]["switch"],
                ]:
                    page.goto(base + url)
                    for w in (
                        320,
                        360,
                        374,
                        375,
                        390,
                        401,
                        410,
                        411,
                        414,
                        430,
                        440,
                        441,
                        450,
                        451,
                        600,
                        640,
                        760,
                        761,
                        768,
                        820,
                        821,
                        851,
                        900,
                        1020,
                        1024,
                        1120,
                        1121,
                        1199,
                        1200,
                        1280,
                        1301,
                        1310,
                        1311,
                        1401,
                        1536,
                        1920,
                        3440,
                    ):
                        page.set_viewport_size({"width": w, "height": 900})
                        data = page.evaluate(MEASURE)
                        total["width_checks"] += 1
                        if data["problems"]:
                            issues.append([url, w, data["problems"]])
            ctx.close()
        result = {"engine": engine, "version": browser.version, **total, "issues": issues}
        if report:
            report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(
            "Elapsed",
            round(time.time() - start, 1),
            json.dumps(result, ensure_ascii=False)[:900],
            flush=True,
        )
        browser.close()
    assert not issues, len(issues)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", type=int)
    p.add_argument("engine", choices=["chrome", "webkit"])
    p.add_argument("--report", type=Path)
    p.add_argument("--quick", action="store_true")
    args = p.parse_args()
    test(**vars(args))
