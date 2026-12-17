# Chloride.ca content library

The December 17, 2026 capture contains **178 page paths in 89 English and French pairs**. Each path has an editable Markdown reading copy and a structured JSON record. There are 188 JSON files in this library including the page index and nine shared data files.

[Search the archive](../../docs/content/lookup.html) · [Page paths](page-index.json) · [Language pairs](../../docs/content/language-pairs.csv) · [Search audit and migration plan](../../docs/content/SEO-AEO.md) · [Build the website](../../project/README.md)

**To change the working site, edit [project/pages](../../project/pages/) and the shared templates.** This library is a separate extraction of the original public responses. Use a copy for revisions, translation work or importing into another system. The independent builder reads the project files. Changing the library alone leaves the website unchanged.

## Find and read a page

Open the downloaded [search page](../../docs/content/lookup.html) directly in a browser. It includes page text, titles, image alt text, links, social metadata and schema type names. Search words can occur in different places on a page. The filters ignore capitalization and accents. Choose **Responses** to search all 6,975 request and representation records including supplemental prefetch observations by path, MIME type, digest or status. The language filter applies where a language is known. Preview links require the loopback server on port 8787. Keep the original raw HTML and scripts closed except in a text editor because they can contact the old host.

The [page index](page-index.json) uses paths without query strings. For example, compare [the English calcium chloride page](en/products/calcium-chloride/index.md) with [its French translation](fr/produits/chlorure-de-calcium/index.md). Each JSON file names its source URL, raw file and SHA-256. This sample runs from the repository root with Python 3.9 or later.

```python
import json
from pathlib import Path

folder = Path("archive/content")
index = json.loads((folder / "page-index.json").read_bytes())
entry = index["/fr/produits/chlorure-de-calcium"]
page = json.loads((folder / entry["json"]).read_bytes())
print(page["title"])
for table in page["tables"]:
    for label, value in table["rows"]:
        print(label, value)
for item in page["faq"]:
    print(item["question"], item["answer"])
```

The JSON preserves ordered main sections and text blocks, navigation and footer text, all levels of headings, tables, answers including initially collapsed panels, form controls, buttons, IDs, links with source areas, image associations and responsive srcsets. Empty map links use the accessible city name. The `meta`, `headLinks` and `structured` arrays retain individual head entries and parsed JSON-LD in order, including duplicates. The Markdown version focuses on the main copy, with images and outbound page links listed after the text. Whitespace is normalized and HTML entities are decoded. Use the [raw capture](../../site/) for exact bytes, markup, styles and inline scripts.

The public site streams content into placeholders. The extractor resolves these before reading the page, including the homepages where the initial main element contains only a template. The four legal pages hold the main content directly. The application’s embedded route records remain in the original HTML. Separate [component responses](../components.jsonl) retain the router representations.

## Reuse the catalogue and business details

| Material | Contents |
| --- | --- |
| [Products](client/products.json) | Six bilingual product records with slugs, names, formulas, melt labels, formats, feature copy, specifications, image data and FAQ text. The browser field `vol` is kept verbatim. Its meaning and units are unverified. |
| [Applications](client/applications.json) | Eight bilingual use cases with recommendations, sections and guidance tables where available. |
| [Industries](client/industries.json) | Six bilingual industry records, related products and text fragments used to construct each page. |
| [Guides](client/guides.json) | Eight bilingual articles with title, synopsis, body sections, associated products and photographs. |
| [Client navigation](client/navigation.json) and [translations](client/translations.json) | Route templates, localized slugs, phone links, menu labels, calls to action, selector choices, success text and form errors. The navigation file identifies the source scripts. |
| [Locations](locations.json) | The 13 province and territory labels in each language, 16 interactive map pins per language, and 96 city records for 48 places. Each city includes the province or territory from the directory, source population and temperature labels, service description, related pages and image. |
| [Contact references](contacts.json) and [form markup](forms.json) | Public phone and email references, organization schema, and four localized contact or quote forms. The controls include submit buttons and offscreen fields. [Form behavior](../../project/FORMS.md) describes the browser contract and missing delivery service. |

The six client files decode static literals from the public JavaScript without executing it. The extractor joins manifest entries to the associated image, path and copy fields by slug. Generated sentences and page-specific copy may extend those literals. Use individual page exports to confirm the exact published wording. For instance, the original city FAQ supplies the temperature label while the emphasized copy supplies the population label. Values in these files describe the captured pages and have not been independently checked for technical accuracy, commercial availability or suitability.

The [table inventory](../../docs/content/tables.csv) contains 62 product specification rows and 20 application guidance rows. [Pricing mentions](../../docs/content/pricing-mentions.csv) identifies 242 copy blocks using English or French price, cost, rate or tariff terms. It includes spread rates and other uses of those words. The site requests a quote for pricing. No fixed price list, testimonial section, customer reviews, public SDS files, certificates of analysis or downloadable specification sheets were found in the captured material. Preserve business records and supporting documents separately.

## Verify or regenerate

From the repository root, run the independent standard-library check.

```sh
python3 tools/content_verify.py
```

It parses each original with Python's HTML parser and checks the complete body text ignoring whitespace, titles, metadata, headings, links, image paths, form field names, tables and JSON-LD against the exports. It checks each Markdown content block, alias body hashes, language pair coverage, internal link statuses, FAQ consistency and URL inventory coverage. It independently reproduces the [desktop](../../docs/checks/live-desktop.json) and [mobile](../../docs/checks/live-mobile.json) browser fingerprints for the main, header and footer copy, metadata, headings, structured data and form state across all 178 pages and 12 product selections, plus image and link counts. The 616 unique optimized image URLs in the page markup are a subset of the larger set archived from the configured widths.

For optional regeneration, install the `lxml` and `Pillow` versions in [tools/requirements.txt](../../tools/requirements.txt). The first command below regenerates and compares all 381 machine-produced files in temporary storage. The second writes a separate tree to a new destination. Neither command reads the live website.

```sh
python3 tools/content.py
python3 tools/content.py --output ../chloride-content-export
```

The extraction tools target this specific capture and deliberately check its assumptions. Keep the original library intact when adapting them to a different build.
