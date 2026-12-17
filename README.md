# Chloride.ca preservation and reconstruction

**December 17, 2026 · Canada · English and Français**  
All 178 discovered page paths can be edited and built independently. Preserve the original service until private data is backed up and replacement quote and contact delivery are working. This project covers the publicly served website. It contains no lead database, delivery service or original development repository.

[Start here](docs/RESTORE.md) · [Search the archive](docs/content/lookup.html) · [Visual gallery](reference/index.html) · [Editable site](project/README.md) · [Verification](docs/VERIFICATION.md) · [Retirement decision](docs/RETIREMENT.md)

## Start a local preview

From the root of this copy, with Python 3.9 or newer, run the following commands. No downloads or package installation are required.

```sh
python3 tools/verify.py
python3 project/serve.py export 8787
```

Open [the English homepage](http://127.0.0.1:8787/) or [the French homepage](http://127.0.0.1:8787/fr). Stop the server with Ctrl+C. For an edited build, use `python3 project/build.py my-build` and serve `my-build` instead. Work from a copy of [project](project/). The prebuilt [export](export/) can be regenerated at any time. Website URLs are root-relative. Open the gallery and search HTML directly from disk after cloning or extracting. GitHub's file viewer displays the HTML source.

Keep the raw capture off public web servers. Its HTML contains the site's original executable scripts. The local preview uses independent JavaScript, blocks remote requests and explicitly simulates forms using synthetic data. Calling a phone link can open a dialler.

## Inventory

| Group | What was recovered |
| --- | --- |
| [Pages](docs/content/pages.csv) | 89 English and 89 French routes. The 89 [translation pairs](docs/content/language-pairs.csv) include product, application, industry, city, guide, delivery, company, legal, contact and quote pages. |
| [Business data](archive/content/README.md) | 188 JSON and 178 Markdown exports. Six product families, eight applications, six industries, eight guides and 48 cities per language. 20 tables with 82 rows and 399 question and answer pairs across both languages. Pricing is by quote. |
| [Original responses](docs/CAPTURE.md) | 2,711 URL records, 1,155 alternate image representations and 380 React data responses in the primary inventory. A supplemental manifest reconciles the Next.js prefetch requests separately. |
| [Graphics and fonts](docs/checks/assets.csv) | 77 WebP source images, one social card, SVG and ICO icons, 27 font files, one stylesheet and 15 first-party scripts including two build manifests. Each WebP source has 15 size requests in both WebP and JPEG. Three external scripts are kept as evidence. |
| [Visual reference](reference/README.md) | 422 lossless screenshots, 422 corresponding rendered DOM snapshots, browser request records, component measurements and responsive testing. |
| [Search and answers](docs/content/SEO-AEO.md) | 595 JSON-LD blocks, headings, metadata, 7,933 links, search intent, aliases, source inconsistencies and a [migration map](docs/content/migration.csv). |
| [Recovery checks](docs/VERIFICATION.md) | Original-response comparisons, all page and query states in Chrome on desktop and mobile, all recorded image and font responses, pixel comparisons, navigation and offline form exercises. [File hashes](SHA256SUMS) and [build hashes](docs/checks/export.sha256) use SHA-256. |

The [English homepage](reference/images/home-en-desktop.webp) and [French homepage](reference/images/home-fr-mobile.webp) show the source design. Use the [gallery inventory](reference/index.csv) for the remaining views. Read [the form and integration contract](project/FORMS.md) before planning a live replacement.
