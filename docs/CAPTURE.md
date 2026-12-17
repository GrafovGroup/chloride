# Public capture log

Captured December 17, 2026. The anchor for the work was [Chloride.ca](https://chloride.ca/). All live access used ordinary read-only requests, with no submissions or restricted areas. Robots lists `/api/` as disallowed for general crawlers. The form contract was read from the browser code, with no requests to that API. The source service was never changed.

## Coverage and discovery

- Followed both language roots, [robots](../site/robots.txt), [sitemap](../site/sitemap.xml), [llms.txt](../site/llms.txt), [manifest](../site/manifest.webmanifest), canonicals, alternates, JSON-LD, rendered links, HTML attributes, resource preloads, image sets, CSS and embedded data. All 178 paths were present in both the sitemap and reachable graph. The 12 hero choices form a separate class of query strings. The English slug is reused in both languages.
- Reviewed the public Next.js [build manifest](../site/_next/static/BOC0M7McBSbTpK4LLO_ue/_buildManifest.js) and [static route manifest](../site/_next/static/BOC0M7McBSbTpK4LLO_ue/_ssgManifest.js). The ten material, application, industry, guide and city route families match the two languages in the inventory. The rewrites arrays were empty. The public client data supplies slug pairs, menus, display names and image paths. Verified the hydrated links against captured URLs and examined additional resources from the React payloads.
- Tested every non-root page with a trailing slash. All 177 returned 308 and named the corresponding slashless address. HTTP upgraded to HTTPS on the ten sampled addresses, retaining the requested hostname. The HTTPS www host mirrors the apex. All 933 successful www bodies, including all 190 page and quote-choice requests and 616 image set URLs, matched their apex equivalents byte for byte. The website's links and public certificate did not identify another Chloride.ca web property.
- Checked opposite-language slug variants, short product routes, examples of city and product combinations, regional and top-level alternatives, manifests, indexes, feeds and public discovery documents. See [extra seeds](../tools/seeds.tsv) and [migration table](content/migration.csv). All 114 observed 404s are supplemental checks. They have one identical 404 body, including French-prefixed probes. No 404 was required by a recorded page. All 178 actual page titles were distinct. No successful content page resembled the fallback.
- Searches of the public index for both languages, www results, local and product terms and PDF files revealed no additional current page or download. The Internet Archive CDX endpoint returned its temporary outage page during discovery. The capture is of the current service. Without access logs, search account exports, a hosting export and private repositories, no crawler can rule out all historical, parameterized, experimental, unpublished or unreferenced material.
- No linked downloadable PDF, spreadsheet, word-processing document, audio or video file surfaced. The site describes supplying SDS, specifications and certificates. It did not expose a download collection for these documents. Business claims and pricing references are preserved as published and require owner review before reuse.

## Which numbers count what

| Manifest | Rows | Meaning |
| --- | ---: | --- |
| [Primary responses](../archive/responses.jsonl) | 2,711 | 2,410 successes, 10 permanent HTTP upgrades, 177 slash redirects and 114 tested missing addresses. Includes the 933 www aliases and three tracking-related scripts. |
| [WebP](../archive/webp.jsonl) | 1,155 | Same optimizer URLs as the main-domain JPEG fallbacks, requested with a modern browser image Accept header. |
| [React components](../archive/components.jsonl) | 380 | A full route representation and a route tree for each of 178 page paths and 12 quote choices. The headers distinguish these from HTML, even when the URL is identical. |
| [Prefetch](../archive/prefetch.jsonl) | 2,729 | Exact browser request keys and safe headers observed in [rendering](../reference/requests.json). These were blocked in the screenshot runs and fetched read-only in a separate pass. 2,621 bodies matched the already archived tree for that target. An additional 108 segment responses were stored and read twice more. |

The [search inventory](content/lookup.html) has **6,975 observations**, covering 5,587 different URL strings. There are 4,354 response-body files containing 2,845 distinct payload hashes, 163,339,485 bytes in those files. Equivalent responses may share a file. Counts are not a measure of the number of pages. All 4,246 main records received independent second and third checks. The extra 2,729 requests are covered by the tree comparisons and the segment rechecks.

## File map

The untouched response files contain entity bytes after transport decompression. HTTP framing, transport compression, cookie jars, secrets, visitor accounts and unsanitized headers are outside the archive. Manifests contain retrieval time in UTC, original address, status, MIME type, selected headers, byte count, relative path and SHA-256. The primary manifest records discovery sources, redirects, final address and response status. The other manifests identify request headers and applicable resource type.

| Folder | Contents |
| --- | --- |
| [site](../site/) | Apex path tree with 178 original HTML documents, one stylesheet, 15 first-party JavaScript files, 27 WOFF2 files, 80 graphics and four discovery files. Page files are stored under their route as index.html even though public routes omit the slash. |
| [archive/aliases](../archive/aliases/) | www responses. Use the inventory to resolve hashed paths and content types. |
| [archive/queries](../archive/queries/) | 12 primary quote choices and two cache-busted icon addresses. |
| [archive/observations](../archive/observations/) | Raw redirect and error bodies, including empty bodies where served. |
| [archive/variants](../archive/variants/) | 1,155 default optimizer responses. These retain the source .webp basename but have JPEG bytes. Read the MIME column. |
| [archive/webp](../archive/webp/) | 1,155 browser-negotiated WebP responses used in the reconstruction. |
| [archive/components](../archive/components/) and [archive/segments](../archive/segments/) | Public React server component data, in addition to original inline scripts preserved in every HTML response. |
| [archive/integrations](../archive/integrations/) | Public experiment, heatmap and lazily referenced replay scripts. Treat as inert evidence. They are excluded from the independent preview. |
| [archive/content](../archive/content/) | Reusable JSON and Markdown. The separate [editable project](../project/) owns the working templates and files. |
| [reference](../reference/) | Lossless visuals and compressed serialized DOM evidence, with source and viewport measurements. |

The 80 original graphics are 77 public WebP files, a 1200 × 630 social card, one SVG and one ICO. There are also 182 inline SVG occurrences with three distinct markup strings in the HTML. Source resolution means the original file referenced by the optimizer, not an unpublished design master. The 77 images include 48 cities, six products, eight applications, six industries, eight guides and the Canada map. Public optimizer configuration names quality 75 and widths 32, 48, 64, 96, 128, 256, 384, 640, 750, 828, 1080, 1200, 1920, 2048 and 3840. Every combination was retrieved in both representations. Higher requested sizes sometimes return the same dimensions and bytes. Both representations have 976 distinct payloads each. An AVIF-only sample returned JPEG. [Chrome decode results](checks/assets.csv) give the source, requested and decoded dimensions and hash of every image and font response.

## Capture tools and boundaries

[Capture](../tools/capture.py), [negotiation](../tools/negotiated.py), [components](../tools/components.py), [repeat reads](../tools/reread.py), [prefetch](../tools/prefetch.py) and the explicit `--live` mode of [browser comparison](../tools/browser.py) contact public services. They are retained for methodology and provenance. Their routes, build identifier and assertions describe this particular installation. Do not run them against a retired or reassigned host. Work in a new isolated directory if a future authorized capture is needed. The tested recovery process requires none of these network operations.

[Search audit](content/SEO-AEO.md) · [Verification](VERIFICATION.md) · [Restoration](RESTORE.md)
