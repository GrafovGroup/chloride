"""Synthetic customer journeys. Mock the Formspree network boundary in every mode."""

import json
import mimetypes
import sys
from email import policy
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parents[1]
ROUTES = json.loads((HERE.parent / "project/routes.json").read_text())
MOCK = "https://private-preview.invalid"
ENDPOINT = "https://formspree.io/f/xwlbwrzy"
FORM = "/request-a-quote"


def exercise(engine, preview, release):
    results = []
    errors = []

    def stage(context, root):
        # Every request is fulfilled from disk, mocked or aborted. There is no pass-through.
        state = {"mode": "fail", "calls": 0, "body": {}}

        def intercept(route):
            req = route.request
            if req.url.startswith(MOCK + "/") and req.method == "GET":
                filename = root / urlsplit(req.url).path.lstrip("/")
                if filename.is_dir():
                    filename = filename / "index.html"
                if filename.is_file() and root in filename.resolve().parents:
                    mime = mimetypes.guess_type(str(filename))[0] or "application/octet-stream"
                    return route.fulfill(path=filename, content_type=mime)
            if root == release and req.url == ENDPOINT and req.method == "POST":
                assert req.headers.get("accept") == "application/json"
                payload = (
                    b"Content-Type: "
                    + req.headers["content-type"].encode()
                    + b"\r\n\r\n"
                    + req.post_data_buffer
                )
                state["body"] = {
                    part.get_param("name", header="content-disposition"): part.get_content()
                    for part in BytesParser(policy=policy.default).parsebytes(payload).iter_parts()
                }
                state["calls"] += 1
                cors = {"Access-Control-Allow-Origin": MOCK}
                if state["mode"] == "fail":
                    return route.fulfill(
                        status=422,
                        headers=cors,
                        json={"errors": [{"field": "email", "message": "Mock rejection"}]},
                    )
                if state["mode"] == "down":
                    return route.abort()
                if state["mode"] == "limit":
                    return route.fulfill(status=429, headers=cors, json={"error": "Synthetic limit"})
                return route.fulfill(status=200, headers=cors, json={"ok": True, "next": MOCK + "/"})
            errors.append((req.method, urlsplit(req.url).path))
            route.abort()

        context.route("**/*", intercept)
        return state

    with sync_playwright() as pw:
        browser = pw.webkit.launch() if engine == "webkit" else pw.chromium.launch(channel="chrome")
        for width in [1440, 390]:
            for fr in [False, True]:

                def path(en):
                    return ROUTES[en]["switch"] if fr else en

                for root in [preview, release]:
                    prod = root == release
                    ctx = browser.new_context(
                        viewport={"width": width, "height": 880},
                        has_touch=width < 500,
                        service_workers="block",
                        reduced_motion="reduce",
                        locale="fr-CA" if fr else "en-CA",
                    )
                    mock = stage(ctx, root)
                    page = ctx.new_page()
                    page.set_default_timeout(3200)
                    page.on("pageerror", lambda e: errors.append(("JS", str(e)[:100])))

                    def go(en):
                        page.goto(MOCK + path(en))

                    def loc(css):
                        return page.locator(css)

                    def click(css):
                        loc(css).first.click()

                    if not prod:
                        go("/")
                        click('[data-step="1"]')
                        assert loc(".counter b").inner_text() == "02"
                        click('[data-step="-1"]')
                        assert loc(".counter b").inner_text() == "01"
                        if width < 500:
                            click(".menu-toggle")
                        for i in range(4):
                            group = loc(".nav-group").nth(i)
                            group.locator("summary").focus()
                            page.keyboard.press("Enter")
                            expect(group.locator(".menu-items")).to_be_visible()
                            page.keyboard.press("Escape")
                            expect(group.locator("summary")).to_be_focused()
                        if width < 500:
                            page.keyboard.press("Escape")
                        click(".hero .gold")
                        loc(".filters select").select_option("water-treatment")
                        assert loc(".cards .card:visible").count() == 2
                        click("button.compare")
                        assert loc("#comparison tbody tr:visible").count() == 2
                        click("#comparison tbody tr:visible a[data-quote]")
                        expect(loc("#quote-product option:checked")).to_have_attribute(
                            "data-slug", "sodium-chloride"
                        )
                        page.go_back()
                        expect(loc("#comparison")).to_be_visible()
                        expect(loc(".filters select")).to_have_value("water-treatment")
                        go("/cities")
                        loc(".search input").fill("montreal")
                        assert loc(".city-grid a:visible").count() == 1
                        click(".city-grid a:visible")
                        click(".detail a[data-quote]")
                        expect(loc("#quote-deliveryPoint")).to_have_value("Montréal" if fr else "Montreal")
                        go("/products/calcium-chloride")
                        click('a[href="#faq"]')
                        click("#faq summary")
                        expect(loc("#faq details p").first).to_be_visible()
                        click(".detail a[data-quote]")
                        expect(loc("#quote-product option:checked")).to_have_attribute(
                            "data-slug", "calcium-chloride"
                        )
                        page.goto(MOCK + path(FORM) + "?product=unknown")
                        assert not loc("#quote-product").input_value()
                    for key in [FORM, "/contact"]:
                        go(key)
                        kind = "quote" if key == FORM else "contact"
                        before = mock["calls"]
                        if prod:
                            assert page.evaluate("typeof window.formspree") == "function"
                        click("[type=submit]")
                        assert loc("[aria-invalid=true]").count() == (5 if key == FORM else 3)
                        if key == FORM:
                            loc("#quote-product").select_option(index=2)
                            loc("#quote-volume").fill("10 t")
                            loc("#quote-deliveryPoint").fill("Test City")
                        loc("[name=name]").fill("Preview Test")
                        loc("[name=company]").fill("Local testing")
                        loc("[name=email]").fill("invalid")
                        loc("[name=phone]").fill("11")
                        loc("textarea").fill("Short")
                        click("[type=submit]")
                        assert loc("[aria-invalid=true]").count() == 3 and mock["calls"] == before
                        loc("[name=email]").fill("demo@example.invalid")
                        loc("[name=phone]").fill("613-555-0148")
                        loc("textarea").fill("Synthetic enquiry for local testing only")
                        if not prod:
                            click("footer [data-switch]")
                            expect(loc("textarea")).to_have_value(
                                "Synthetic enquiry for local testing only"
                            )
                            if key == FORM:
                                expect(loc("#quote-product option:checked")).to_have_attribute(
                                    "data-slug", "magnesium-chloride"
                                )
                                expect(loc("#quote-volume")).to_have_value("10 t")
                            assert "demo" not in page.url and "Test" not in page.url
                            click(".mast [data-switch]")
                            expect(loc("[name=email]")).to_have_value("demo@example.invalid")
                        else:
                            mock["mode"] = "fail"
                            click("[type=submit]")
                            expect(loc("[name=email]")).to_have_attribute("aria-invalid", "true")
                            expect(loc("[name=email]")).to_be_focused()
                            for mock["mode"] in ("down", "limit"):
                                click("[type=submit]")
                                expect(loc("[role=alert]")).to_be_visible()
                                expect(loc("textarea")).to_have_value(
                                    "Synthetic enquiry for local testing only"
                                )
                                expect(loc("[type=submit]")).to_be_enabled()
                            mock["mode"] = "success"
                        # Two simultaneous attempts are coalesced, even for programmatic submissions.
                        page.evaluate(
                            """() => {const f=document.querySelector("form"); f.requestSubmit();f.requestSubmit()}"""
                        )
                        expect(loc("[data-fs-success]")).to_be_visible()
                        assert mock["calls"] == before + (4 if prod else 0), mock["calls"]
                        if prod:
                            data = mock["body"]
                            assert data["language"] == ("fr-CA" if fr else "en-CA")
                            assert data["type"] == kind and data["subject"].startswith("Chloride.ca")
                            assert data["email"] == "demo@example.invalid" and data["_gotcha"] == ""
                            assert data["company"] == "Local testing" and data["message"].startswith(
                                "Synthetic"
                            )
                            if key == FORM:
                                assert (
                                    "magn" in data["product"].lower()
                                    and data["volume"] == "10 t"
                                    and data["deliveryPoint"] == "Test City"
                                )
                        click(".confirmation button")
                        expect(loc("[name=email]")).to_have_value("")
                    ctx.close()
                    results.append((width, fr, prod, mock["calls"]))
                    print("Pass", results[-1], flush=True)
        browser.close()
    assert not errors, errors[:3]
    print(
        engine,
        len(results),
        "journeys, intercepted POSTs",
        sum(x[-1] for x in results),
        "real deliveries 0",
    )


if __name__ == "__main__":
    exercise(sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
