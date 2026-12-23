# Verification record

The comparison baseline is the original preservation at `c307e69`. The rebuilt preview and delivery-enabled files were generated separately. The original public capture and recovery ZIP remained unchanged.

| Scope | Observed result |
| --- | --- |
| [Preview](preview.json) and [release](release.json) | Each contains 178 sitemap pages, 89 reciprocal language pairs, 178 distinct titles, 178 distinct main headings, 177 slash redirects and 12 original product selections. Every route is reachable within two links of its language homepage. |
| Navigation | 15,936 internal link occurrences including fallback navigation, 837 fragment references, no unresolved internal destination. The twelve misdirected product FAQ links now open the product's own questions. Header and footer retain the counterpart page. |
| Search and answers | 589 JSON-LD blocks after six redundant breadcrumbs were removed. All 424 visible FAQ answers matched their JSON-LD, including 25 new French entries. 20 article and specification tables with 82 rows. All canonicals, alternates and discovery files matched. Four legal title suffixes and four form descriptions were adjusted. |
| [Legacy media](image-check.txt) | 1,155 original image optimizer requests returned status 200 and the same SHA-256 digest as the archived WebP. The [mapping](legacy-images.tsv) is implemented by the [production rules](../hosting/apache.conf). |
| [Chrome](chrome.json) and [WebKit](webkit.json) | Each engine passed 190 desktop and 190 phone page and quote visits. Each also passed 518 additional layout probes between 320 and 3,440 pixels. No unexpected external requests, missing image decodes, page errors, console errors or horizontal page overflow were observed in these visits. The server also returned the expected 114 missing-page statuses. |
| [Chrome forms](chrome-forms.txt) and [WebKit forms](webkit-forms.txt) | Each report lists viewport width, French mode, delivery-enabled build and number of intercepted requests per journey. Eight journeys per engine covered product selection, filtering, language changes, city carryover, keyboard menus, invalid data, field rejection, disconnects, rate limiting, retry, duplicate prevention and reset. 64 total synthetic POST attempts were intercepted. Zero reached Formspree. |
| [Accessibility](accessibility.json) and [additional checks](review.txt) | Automated checks with axe-core across 15 routes on two viewport sizes reported no violations in the selected rules. Also checked the two languages with JS disabled, reduced motion, and 16 layouts equivalent to a 1440-pixel display at 200% zoom. These are browser emulations and automated checks, not a certification or a physical-device test. |
| [Preview checksums](preview.sha256) and [release checksums](release.sha256) | 1,457 preview files and 1,459 delivery-enabled output files, each with a path and SHA-256. Run the checksum verification from inside the corresponding output directory. |

The [review gallery](../review/index.html) contains 32 full-page examples and the four original homepage captures. The original site did not supply verified article dates, sales prices, mailbox access or private business systems. The post-launch checks below cover live delivery. Analytics, technical claims and search rankings need separate verification. See the [handoff](../README.md).

## December 23, 2026 public release

The [production package](../hosting/README.md) was verified on an isolated Apache listener, on the new host and after DNS publication. The [live HTTP run](hosted.json) passed 2,808 checks with zero failures. Requests went to the public domain using normal name resolution and certificate validation.

| Group | Checks | What passed |
| --- | ---: | --- |
| Pages | 178 | All canonical responses matched the production HTML byte for byte. |
| Public files | 1,278 | Every non-HTML asset in the deployed tree matched the expected bytes. |
| Image requests | 1,155 | Legacy WebP routes served the correct images and content type. |
| Trailing slashes | 177 | Redirects used 308, retained the query and led to the expected canonical URL. |
| Other | 20 | Three host and protocol redirects, six localized error cases, ten repeated French entry checks and one quote with a product preset. |

A separate check revisited the original 114 missing paths. 113 served the matching English or French 404 page. The old `/index.html` path now redirects to `/` with 308. An initial intermittent French directory redirect on the host and a recursive error response were resolved before the DNS switch. The [file manifest](whc.sha256) includes server rules and the error handler. Both are tested by their HTTP behaviour, without exposing server code.

At desktop and mobile widths, the browser opened both homepages and navigated from the de-icing filter to calcium chloride and a preselected quote. Switching to French retained the product. The phone menu reached Contact and the language switch returned to English. All four forms had production delivery enabled at the requested Formspree URL. The initial launch checks used read-only requests.

## Post-launch checks

On December 23, 2026, one labelled test went through each live contact and quote form in English and French. The browser confirmed all four submissions. Four distinct Formspree notifications in the destination inbox matched the test references, form types and languages. Reply handling was outside this test.

The shared footer no longer includes the image disclaimer. A comparison with the launch package confirmed that only the disclaimer and its dedicated CSS rule changed. All 178 canonical pages, both localized 404 responses and the stylesheet matched the updated deployment byte for byte over HTTPS. The 61 additional HTTP checks passed. Both homepages retained their footer links at 390 and 1,440 pixels. The 32 desktop and mobile examples in the review gallery were regenerated from the updated preview.

Every telephone link displays **1-833-40-CHLOR (24567)**. The five digits in parentheses correspond to CHLOR. All 540 links across both languages, including the two error pages, use the complete dial target `tel:18334024567`. The two FAQ schema answers also include the suffix. The organization records retain their full numeric telephone fields. No call was placed.

Chrome and WebKit each checked the header and homepage buttons at 126 widths per language. The number and its suffix share the same font, weight, size and colour. The header uses the navigation typography on desktop and matches the language switch on smaller screens. Both parts stay on one line. On screens up to 820 pixels wide, the phone link and language selector share a row above the logo. The browser checks also cover contact information, inline links, sidebar cards and the footer.

Only the stylesheet changed in the phone styling release. One initial Chrome run missed the city prefill. The isolated rerun passed, as did 16 more city selections and the live English and French quote journeys. These checks sent no enquiries.

All 178 canonical pages, both localized 404 responses and the stylesheet matched the deployment package. The 61 additional HTTP checks passed. The review gallery and SHA-256 manifests reflect this release.
