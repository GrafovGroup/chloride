# Verification record

The baseline can be rebuilt from the 1,819 files in [project](../project/). Its 1,452-file [static export](../export/) has a [path and SHA-256 list](checks/export.sha256). The digest of that list is `5783d3a3a2cf3a8117a56953ce2b1acd777b9642b092b72cd56d27cd6a25f407`. The output consists of 178 page files, a 404 file, 1,267 original or negotiated assets and discovery files, four local scripts, the adjustment stylesheet and a redirects file.

## Comparison with the public service

All dates are December 17, 2026 in UTC. Each recheck follows the initial read of that address. Independent passes overlapped in time.

| Read | Interval | Result |
| --- | --- | --- |
| Primary and representation captures | 06:11:12–06:16:54 | 4,246 records. See [the four manifests](CAPTURE.md). |
| [Second pass](../archive/second.csv) with curl | 06:13:55–06:21:58 | 4,246 equal bodies, statuses, media types and redirect locations |
| [Third pass](../archive/third.csv) in a separate Python process | 06:16:28–06:24:07 | 4,246 equal on the same criteria |
| [Deferred browser data](../archive/prefetch.jsonl) | 06:22:42–06:27:59 | 2,621 exact router-tree matches. 108 additional segments saved, then read twice more with no changes. |

All 178 pages and 12 quote-choice URLs were requested again in two independent browser profiles. Their HTML hashes and response codes matched the main inventory. The Chrome comparison fetched just the public documents from the live host and supplied their styles, images, fonts and JavaScript from verified local bytes. It blocked analytics, API calls and speculative fetching. The comparison reflects the base website, without personalized experiments. The [desktop](checks/live-desktop.json) and [mobile](checks/live-mobile.json) records include a live response digest and normalized render data for each address.

## Independent extraction and static reconstruction

- Reimporting from the original documents, assets and client data plus the handwritten offline controls matched all 1,819 editable project files by path and digest. Building from that reimport in a separate directory matched the 1,452-file preview. No production runtime or deployment account was used.
- Regenerating the content and search files reproduced 381 outputs byte for byte. A separate Python standard-library parser compared all 178 JSON and Markdown page exports with the original HTML. It checked page text, headings, controls, links, document head, structured data, tables, FAQ pairs, query aliases and image references. Its render comparisons include localized preselection for all 12 quote choices.
- Static comparison of every rebuilt page checked the original metadata, titles, all 595 JSON-LD values, main text and navigation. It resolved 7,227 internal anchor occurrences and all 180 fragments. The other 706 anchors invoke telephone handlers and were not dialled. The 399 FAQ pairs matched their visible equivalents. The two header switches on each page use reciprocal language paths.
- The project file checks compared 1,269 non-script asset responses with their built files, including two query forms of the icons. The 60 CSS resource references resolve. A separate offline browser loaded all 54 WOFF2 response records and decoded all 3,090 image response records, including aliases, graphics and negotiated sizes. The [asset evidence](checks/assets.csv) records dimensions, source URL and digest. Every optimizer width equalled the smaller of the requested width and source width.
- The preview returned all 1,452 files over local HTTP with the expected bytes. All 177 captured path redirects preserved a test query and led to a 200. All 114 absent paths returned the 404 page with status 404. All 12 selection URLs returned 200. Host and TLS behaviour requires server configuration.

## Browser and appearance

Chrome 159.0.8154.107 ran in English and French at 1440 × 1000 desktop and 390 × 844 touch-emulated mobile widths. Each offline run creates fresh browser contexts with service workers disabled and allows only GET requests to its loopback preview. It blocks and records other requests, failed resources, HTTP errors, console errors and exceptions. The final [page report](checks/pages.json) includes 380 successful page and quote renders, 444 image instances, 798 FAQ exercises and zero observed errors. All 380 matched the live render comparisons.

The comparison checks the language, titles, heading list, main and shared text, schema values, metadata, canonical and alternate links, ordered anchor destinations and labels, image dimensions, field defaults, webfont families and weights, and page dimensions. It ignores formatting whitespace in block text, the added simulation message and transient fallback font faces. Static and pixel checks supplement this normalization. Browser runs during development exposed a preview connection backlog and a 16 px gap after forms. The final pass used the corrected server and styles.

The [422 references](../reference/index.csv) include 356 full canonical page views, four error views and 62 control states. A lossless pixel comparison of the 356 full page views found identical dimensions for all, and 224 matched every pixel. Across 884,257,590 pixels, 3,807 had a grayscale absolute difference above 8 on the 0–255 scale. The worst individual view was below 0.028% by this measure. Residual differences include fine edges and image rendering. Full-page captures use reduced motion, loaded fonts and decoded images so offscreen content is visible.

[Interaction comparisons](../reference/interaction-comparison.json) cover 62 states. The 54 states outside active field editing matched geometry and scroll. Eight actively edited forms show a local simulation warning. The rebuilt homepages also passed 80 layout probes covering 40 widths in both languages. [Design notes](../reference/README.md) show the original clipping, CSS tokens, breakpoints and comparison method. The [synthetic controls check](checks/interactions.json) tested both menus and language changes, six product choices per language and viewport, FAQ controls, invalid fields, phone checks and an explicitly simulated success. No request reached a real form endpoint.

These checks use Chrome emulation, not physical phones or every browser engine. They do not verify calls, mailbox ownership, delivery, backend processes, cookies held by visitors, lead retention, live analytics, search ranking, crawl history or private accounts.

## Repeat the checks without the old site

First follow [restoration](RESTORE.md). The standard checks need Python only. To repeat browser diagnostics, install the optional dependencies and have Google Chrome available. Run a local preview at port 8787 in another terminal and choose an output folder outside the preserved materials.

```sh
.venv/bin/python tools/content.py
.venv/bin/python tools/visual_verify.py reference
.venv/bin/python tools/browser.py /tmp/chloride-run --port 8787 --pixels
.venv/bin/python tools/interactions.py 8787
.venv/bin/python tools/asset_check.py /tmp/chloride-run/assets.csv
.venv/bin/python tools/visual_compare.py /tmp/chloride-run/states.json --port 8787
```

Pixel metrics and font selection depend on the browser version and operating system. The file hashes are the environment-independent build test. Do not use the `--live` option after retirement. For two-copy recovery, clone the exact GitHub commit and extract the private ZIP into two separate empty folders. Hash-check both copies, build each to a fresh location outside the project, compare the sets against the baseline and run the browser tests against their own servers. The owner's separate recovery report records the final commit and ZIP checks. Keeping that report outside the package prevents a self-referential archive digest.
