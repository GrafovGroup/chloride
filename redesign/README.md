# Chloride.ca • Bilingual redesign

This is the editable redesign of all 178 public pages. The preservation project at commit `c307e69` stays separate. The [English](https://chloride.ca/) and [French](https://chloride.ca/fr) sites went live on December 23, 2026. The included local preview cannot send enquiries. See the [production build and verification instructions](hosting/README.md).

## Review the website

On this Mac, double-click [Preview.command](Preview.command). It builds a fresh preview, chooses an available loopback port and opens the English homepage. Choose **FR** in the header to switch languages. Control+C closes the temporary preview.

The [local gallery](review/index.html) pairs four original homepage views with the redesign, plus full-page examples of the main journeys. The review files are saved with the redesign. To refresh them after edits, use the review test below.

Python 3.9 or newer is the only build requirement. Run these commands from the directory containing both `redesign` and `project`. Each new build needs an empty or unused destination. HTML files use root-relative paths and must be served over HTTP.

```sh
python3 -B redesign/build.py my-preview
python3 -B redesign/serve.py my-preview 8826
```

Open [English](http://127.0.0.1:8826/), [French](http://127.0.0.1:8826/fr), [the product finder](http://127.0.0.1:8826/#products), [a preselected quote](http://127.0.0.1:8826/request-a-quote?product=calcium-chloride#quote-form) or [Contact](http://127.0.0.1:8826/contact). If the port is occupied, pass 0 and use the address the command prints.

## Editing

| Area | Source |
| --- | --- |
| English and French copy | [English](content/en/) and [French](content/fr/). The filenames use the same English key in both folders, while published paths remain localized. For instance, [this French product](content/fr/products/calcium-chloride.json) publishes at `/fr/produits/chlorure-de-calcium`. |
| Product and application choices | Product records supply names, formulas, forms, images, menu items, quotes and comparison rows. Application records contain the related routes. The de-icing filter also includes the published sodium chloride and ice melt options. The filter is a shortlist, not a site-specific specification. |
| Navigation, templates, layout | [views.py](views.py), [ui.py](ui.py), [style.css](public/style.css) and [interface.js](public/interface.js). The home page has two editable lines in its heading. Text in section bodies is trusted, reviewed HTML. |
| Click to call | The shared `call()` in [ui.py](ui.py) supplies the number and telephone link for the header, homepage, contact pages and footer. The header uses `call(show_digits=True)` to show **1-833-40-CHLOR (1-833-402-4567)** as one link. The parenthetical number and the dial target come from the same digits. |
| Forms | [inquiry.py](inquiry.py) contains the endpoint, fields and labels. [inquiry.js](public/inquiry.js) handles form state, errors and language changes. |
| Images | [Local WebP images](public/media/) and [image provenance and prompts](IMAGES.md). Other media, local fonts and discovery assets come from [project/assets](../project/assets/). |
| Search | [build.py](build.py) uses the original [URL pairs](../project/routes.json), [redirects](../project/redirects.json) and page-level head and JSON-LD files in [project/pages](../project/pages/). It generates visible FAQs and FAQ schema from the same edited text, removes duplicate breadcrumbs and title suffixes, updates form descriptions, translates French home schema and includes the product or article photo. |

Keep the original recovery archive untouched. For future metadata changes, add overrides in the redesign builder or a new redesign content file. Avoid editing a generated output folder as the changes disappear on rebuild.

## Formspree

The matching integration is [Formspree AJAX for vanilla JavaScript](https://help.formspree.io/articles/building-your-form/submit-forms-with-javascript-ajax/). The release uses a regular HTML POST to `https://formspree.io/f/xwlbwrzy` enhanced by the local, unmodified browser distribution of `@formspree/ajax` 1.1.5. The [MIT licence](vendor/Formspree-LICENSE.txt) accompanies the script. No React, bundler, subscription key or CDN is needed in the browser.

Both English and French contact and quote pages share the supplied endpoint. Each submission includes a separate subject, type and language. Contact fields include name, organization, email, optional phone and message. Quotes also include product, estimated volume and delivery destination. The message minimum is 10 characters after trimming leading and trailing spaces. The form also has a honeypot. An unknown product query has no preset. A buyer who needs help can choose the guidance option.

The preview omits the delivery script, uses local-only confirmation and blocks form and network submissions through Content Security Policy. Its simulated result is labelled. In the release, the browser checks inputs and prevents duplicate submissions, keeps entered details on errors and confirms only after the provider accepts the request. A plain HTML form is the fallback if JavaScript or the SDK is unavailable. Delivery to an inbox is separate from provider acceptance.

A deliberate language change uses a one-time, tab-scoped transfer to repopulate the form. The destination consumes and clears the temporary entry. Transfers older than 60 seconds are ignored. The public product slug can travel in the original query string. Contact details, location and notes are excluded from URLs. The selected destination is editable. Disabled session storage can prevent transfer across pages. No analytics or advertising scripts were added.

## Future deployments and migrations

For the current host, use [the WHC package](hosting/README.md). The command below creates a separate **delivery-enabled** directory locally. It does not deploy. Use the default build for private review. Publish only the output of an approved release build. Keep the entire repository, private records and ZIP outside the web root.

```sh
python3 -B redesign/build.py release --production
```

1. Confirm the intended host's HTTPS, apex and www behaviour. Serve `/path/index.html` internally at `/path`, keep the query string and return the existing 177 permanent 308 redirects from `/path/` to `/path`. The release contains a `_redirects` list. Adapt its syntax and precedence to the host. Keep the root, `/fr`, canonical tags, language alternates, social metadata, robots, sitemap and llms.txt. Serve the two localized 404 files with HTTP status 404.
2. Match old image requests to [legacy-images.tsv](verification/legacy-images.tsv). Use the exact path and decoded query fields, including width and quality. The preview internally serves the corresponding local WebP at each original image request URL. A static host needs equivalent rewrite rules. Use `python3 redesign/routes.py release` to regenerate the map. Do not forward arbitrary remote image addresses.
3. Verify that any additional production CSP permits both Formspree form actions and AJAX connections at the exact endpoint. Do not carry the preview server's noindex and blocking HTTP headers into production. Check endpoint ownership, recipient, spam rules, allowed domains, privacy disclosures and reply handling. Verify both published sales addresses with the business. French contact uses ventes@chloride.ca and legal pages retain sales@chloride.ca.
4. Review business and product claims, grades, inventory, service coverage, imagery rights, translations and documents. Article dates were unavailable. Product offers lacked confirmed stock and prices, so the redesign keeps product schema and omits those unsupported offers. This can change rich-result eligibility. Add dates and priced offers only with reliable records.
5. Obtain approval before a controlled live delivery test in either language or form type. Check the hosted routes, redirects and image rules, then confirm the mail reached the authorized inbox and can be replied to. Retain the original host and a rollback plan. The launch left the prior host intact. On December 23, 2026, the destination inbox received all four authorized [live test submissions](verification/README.md#post-launch-checks).
6. After an approved launch, compare search reporting against the prior baseline by page and language. Monitor errors, indexed URLs and qualified enquiries per 100 eligible visits, including direct requests. URL continuity helps preserve search coverage. Rankings can change with a redesign.

## Verification

The [test record](verification/README.md) summarizes what was checked. Browser tests use synthetic input and intercept all simulated Formspree responses. Optional test dependencies are independent of the builder.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r redesign/tests/requirements.txt
.venv/bin/python -m playwright install webkit
.venv/bin/python redesign/tests/audit.py my-preview
.venv/bin/python redesign/tests/audit.py release --production
.venv/bin/python redesign/tests/legacy.py 8826
.venv/bin/python redesign/tests/browse.py 8826 chrome
.venv/bin/python redesign/tests/browse.py 8826 webkit
.venv/bin/python redesign/tests/journeys.py chrome my-preview release
.venv/bin/python redesign/tests/journeys.py webkit my-preview release
.venv/bin/python redesign/tests/review.py 8826
```

These examples assume the preview is running on port 8826, Google Chrome is installed and a local release output is available for the intercepted tests. The archive comparison also reads the original `export` directory. In the portable ZIP you can generate it with `python3 project/build.py export`. The complete original recovery, private notes and Git history are separate from the redesign bundle.
