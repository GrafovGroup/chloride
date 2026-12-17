# Chloride.ca visual reference

Open the [gallery](index.html) directly from disk. Search either language's title or path, or choose **Interactions** for menus, keyboard focus, forms, a product choice, an expanded answer, the service map, a highlighted card and the footer. Open any capture to switch language or viewport while keeping the same subject. **Actual size** shows one image pixel per CSS pixel. Use ← and → to browse in fit mode or Escape to close. Each viewer has a linkable local fragment.

## Coverage and provenance

Chrome rendered the original December 17, 2026 public responses with the site's own CSS, fonts and client scripts. The [response inventory](../archive/responses.jsonl) identifies the HTML and assets. Chrome's [WebP representations](../archive/webp.jsonl) supply the image optimizer responses. The gallery itself works offline and runs no captured site code.

| View | English | French | Total |
| --- | ---: | ---: | ---: |
| Full pages on desktop | 89 | 89 | 178 |
| Full pages on mobile | 89 | 89 | 178 |
| Error pages, both sizes | 2 | 2 | 4 |
| Desktop interactions | 15 | 15 | 30 |
| Mobile interactions | 16 | 16 | 32 |
| **Total** | **211** | **211** | **422** |

The 356 ordinary views cover every [sitemap](../site/sitemap.xml) path. Each language includes the homepage, 12 other top-level pages, six products, eight applications, six industries, eight guides and 48 city pages. The [English error path](images/error-en-desktop.webp) and [French error path](images/error-fr-mobile.webp) both show the original minimal English 404 message. The controls on the two homepages choose from six products. The gallery shows an example of this choice and its corresponding quote selection in both languages.

These are lossless screen captures from the archived deployment. Each source image was decoded before capture, with fonts ready, the reduced-motion preference enabled and animations settled. This keeps offscreen cards visible on full-page captures. The desktop viewport was 1,440 × 1,000. The touch-enabled mobile viewport was 390 × 844. Both used device scale 1, Toronto time, fresh browser contexts, en-CA or fr-CA locales and Google Chrome 159.0.8154.107. Mobile emulation uses Chrome's rendering engine. It cannot establish physical iPhone or Safari behaviour.

Only read-only responses from the local archive were available. All external scripts, link prefetch, API access and outgoing writes were blocked. Validation examples use a synthetic, cancelled event on the isolated copy. Edits use fictitious data and never leave the browser. The screenshots show client behaviour. They cannot verify delivery or server responses.

## Where to compare

| Subject | English | Français |
| --- | --- | --- |
| Home and selector | [Desktop](images/home-en-desktop.webp) · [Phone](images/home-en-mobile.webp) | [Desktop](images/home-fr-desktop.webp) · [Phone](images/home-fr-mobile.webp) |
| Product detail | [Calcium chloride](images/products-calcium-chloride-en-desktop.webp) | [Chlorure de calcium](images/products-calcium-chloride-fr-mobile.webp) |
| Full dropdown | [Products](images/state-nav-products-en-desktop.webp) | [Guides](images/state-nav-guides-fr-desktop.webp) |
| Mobile navigation | [Closed sections](images/state-nav-en-mobile.webp) | [Applications expanded](images/state-nav-applications-fr-mobile.webp) |
| Active card | [Hover](images/state-card-en-desktop.webp) | [Scroll highlight](images/state-card-fr-mobile.webp) |
| Quote flow | [Choice](images/state-choice-en-mobile.webp) · [Prefill](images/state-quote-preset-en-desktop.webp) | [Choice](images/state-choice-fr-mobile.webp) · [Prefill](images/state-quote-preset-fr-desktop.webp) |
| Invalid fields | [Quote](images/state-quote-empty-en-mobile.webp) | [Contact](images/state-contact-empty-fr-desktop.webp) |
| Service map | [Toronto pin](images/state-map-en-desktop.webp) | [Toronto area](images/state-map-fr-mobile.webp) |
| FAQ | [Second answer](images/state-answer-en-desktop.webp) | [Second answer](images/state-answer-fr-mobile.webp) |
| Footer | [Desktop](images/state-footer-en-desktop.webp) | [Phone](images/state-footer-fr-mobile.webp) |

## Layout measurements

The [stylesheet](../site/_next/static/chunks/04htwqg_oyegf.css) defines a 16 px base, a white body and a navy foreground. Inline styles on the [source homepage](../site/index.html) supply most component dimensions. Keep the relative `../media/` paths from the stylesheet to the [font files](../site/_next/static/media/).

| English homepage | Desktop at 1,440 px | Mobile at 390 px |
| --- | --- | --- |
| Header | 72 px row and 1 px lower rule, 1,180 px centred container with 40 px gutters | Same height, 20 px gutters |
| Hero | 76 px vertical padding, 578.59 and 473.41 px columns with a 48 px gap | One 350 px column with a 48 px gap |
| Display headline | Archivo 900, 76 px type, 69.92 px lines, −2.28 px tracking | 31.98 px type, 34.54 px lines, −0.64 px tracking |
| Intro | IBM Plex Sans 400, 17 px type, 28.05 px lines, 520 px wide | Same type, 350 px wide |
| Quote chooser | 520 × 257.41 px, six columns, 6 px gaps | 350 × 321.13 px, three columns, 7 px gaps |
| Continue | IBM Plex Mono 600, uppercase, 13 px text, 488 × 48 px | 318 × 48 px |
| Product heading | Archivo 800, 32 px type, 48 px lines | 23.4 px type, 35.1 px lines |
| Product card | First card 353.33 px wide, image 351.33 × 197.61 px | First card 350 px wide, image 348 × 195.75 px |
| Footer | Four columns, 40 px gaps, 56 px top and 32 px bottom padding before lower row | One column, 20 px gutters, same vertical padding |

The font declarations cover Archivo at 400 through 900, IBM Plex Sans at 400 through 700, and IBM Plex Mono at 400 through 600, in steps of 100. CSS reuses font binaries across weights. Keep the source mappings, unicode ranges and fallback metric overrides. Body copy defaults to 16 px with 24 px line height. The short uppercase section labels use 12 px IBM Plex Mono with 0.16 em letter spacing.

### Components

- The header wordmark uses a 30 × 30 px amber hexagon with the chemical symbol Cl, an 8 px gap and 18 px Archivo 800 branding. The .CA suffix repeats the amber. The desktop navigation uses 12.5 px IBM Plex Mono, uppercase and 0.06 em tracking. Desktop dropdowns overlay content from y = 72 px. The mobile menu adds its height to the header. The header has sticky positioning in CSS. In the captured Chrome session it scrolls out of view on the homepage.
- The hero background is a 120% radial gradient centred at 20% 0% from navy 600 to navy 900 at 55%. An inline 900 × 500 SVG supplies network lines and glow nodes at 50% opacity. The 64 × 6 px amber bar has 22 px vertical margins. The French display heading takes more horizontal space. At 1,440 px the original tracks measure 964.14 and 207.22 px.
- The selector uses a translucent navy panel, a 1 px border, 4 px corners and 14/15/11 px top, horizontal and bottom padding. Buttons have at least 46 px height and 3 px corners. The selected choice changes its border, background, text and specification summary. The continuation link carries a product slug to the quote form.
- Product photos fill 16:9 boxes. At pointer hover cards rise 3 px over 180 ms. At widths up to 768 px the nearest card to the viewport centre can acquire an amber ring, a 2 px lift and scale 1.012. In ordinary motion mode the entry effect runs 550 ms from 18 px below. Map pin pulses repeat every 2.4 s when motion is enabled.
- The English quote form spans 682 px on desktop and 292 px on mobile. Inputs use 15 px text, 11 px vertical and 13 px horizontal padding, a 1 px border and 3 px corners. The name input measures 333 × 46.5 px in a desktop row and 292 × 46.5 px on mobile. The quote message area is 114 px tall. The mobile call and quote strip is fixed to the bottom when eligible and recedes near in-page contact actions. Its visibility depends on viewport position. Use the interaction examples to assess the strip.
- FAQ buttons use 18 px vertical padding and a 16 px gap between label and sign. The first answer starts open. The second-answer examples show the changed panel, sign and vertical flow.

### Breakpoints and original clipping

[The 80 measurements](breakpoints.csv) measure each original homepage at 40 viewport widths between 320 and 1,920 CSS px with the viewport height fixed at 1,000. The grid columns are computed values. `header_clip` gives the rightmost header control's overhang in px. `hero_clip` gives the first section's scroll width minus client width. A hidden body overflow does not guarantee controls are fully visible.

| Width | Original change |
| --- | --- |
| ≤640 px | Headline uses clamp(26px, 8.2vw, 40px), 1.08 line height and wrapping anywhere. Section headings use clamp(20px, 6vw, 28px). Hero actions stack. |
| 640 px | Small responsive utilities start at 40 rem, overlapping the narrow rule at this width. |
| 768 px | Two-column product and application grids, four-column footer and stats. The fixed call strip hides. Gutters remain 20 px through 768 px and expand to 40 px at 769 px. |
| 1,024 px | Desktop menu and two-column hero, product grid in three columns, applications in four, and selector in six. |
| 1,280 px | Desktop navigation gaps increase from 20 to 24 px. |
| 1,536 px | Header telephone link becomes visible. |

The original header clips the menu by about 4.6 px at 320 px. The controls fit by 325 px. At 1,024 px the rightmost control extends by 127.56 px in English and 219.52 px in French. The English controls fit at 1,152 px. The French controls fit at 1,356 px, then clip again at 1,536 px until 1,606 px. The French hero's supply panel also extends beyond the viewport at 1,024 px, with the last measured 1 px overhang at 1,337 px. The two gallery widths avoid these defects. Keep these measurements when evaluating any responsive corrections in the editable project.

### Colour references

| Source variables | Hex |
| --- | --- |
| `--navy-900`, `--primary`, `--bg-dark` | #0b1f38 |
| `--navy-800`, `--primary-dark` | #081628 |
| `--navy-700`, `--primary-light`, `--text`, `--surface-dark` | #0f2742 |
| `--navy-600` | #13294a |
| `--navy-border`, `--navy-border-2` | #1d3a5e, #27456e |
| `--accent`, `--accent-light` | #f59e0b |
| `--accent-on-light`, `--accent-dark` | #9a5b1f |
| `--accent-tint-bg`, `--accent-tint-border` | #fff7ec, #f5d9a8 |
| `--light-canvas`, `--bg-section` | #f4f6f9 |
| `--card-border-light`, `--input-border` | #e4e9f0, #d4dce6 |
| `--text-on-light` | #3c4d62 |
| `--text-on-light-2`, `--text-light` | #52647a |
| `--text-on-dark`, `--text-on-dark-2` | #aebdd0, #8aa0b8 |
| `--muted-mono` | #7e93ab |
| `--bg`, `--surface` | #ffffff |

## Comparison with the independent build

The [interaction report](interaction-comparison.json) pairs each original interaction with a fresh render of the rebuilt project at the same size, browser locale and scroll target. The playback guard blocks everything except local preview GET requests and checks WebSockets, HTTP failures, exceptions and console errors. All 62 exercises completed without reported errors. Page titles, language tags, invalid-field counts and control values matched in every exercise.

| Result | Captures | Interpretation |
| --- | ---: | --- |
| Identical RGB pixels | 34 | The complete viewport matched byte for byte after decoding. |
| Small pixel differences | 20 | Document geometry and scroll positions matched. Differences included photo resampling and fine text edges. |
| Focused form edits | 8 | The offline warning appears when a form has focus. It adds 35–55 px of document height. Two mobile scroll positions also changed slightly. |

For the 54 cases outside focused editing, at most 0.030% of pixels changed by more than 8 out of 255 in any colour channel per capture. The maximum per-capture mean absolute channel difference was 0.01008 out of 255. These measured values describe this run. Chrome rasterization, especially after pointer movement, can vary on repeat runs. The rebuilt homepage checks recorded zero header overhang, first-section clipping or headline overflow in all 80 width and language combinations. This test covers two homepages across the width range. The complete site is represented separately at the two gallery widths.

## Using the evidence

The [screenshot inventory](index.csv) lists each capture with its URL, destination, timestamp, browser and digest. [Measurements](measurements.json) list the source URL and body digest, viewport, scroll position, image and DOM paths, file dimensions, loaded font declarations, sections, controls and computed styles. Each selector measures its first match. Boxes contain x, y, width and height in CSS pixels relative to the viewport. Zero dimensions can indicate hidden desktop or mobile controls. The DOM digest covers the decompressed HTML. [Requests](requests.json) associate captures with supplied responses and blocked requests, including safe Next.js prefetch headers. [Links](links.json) maps each distinct rendered anchor target to the captures on which it appears.

Files under [dom](dom/) are compressed serializations of hydrated public HTML, including original scripts. Inspect them as text. Opening raw HTML in a normal browser can contact outside services. Property-only form values may be absent from serialized markup, so the measurements include a separate `controlValues` object. Use the editable project for a functional offline preview.

### Repeat the capture

Run the following from the repository root with Playwright for Python, Pillow and Google Chrome installed. The gallery and static website do not need these capture tools. The reference used Python 3.9.6, Playwright 1.60.0 and Pillow 11.3.0.

```sh
python3 tools/visual_verify.py reference
python3 tools/visual.py /tmp/chloride-comparison
python3 tools/visual_gallery.py /tmp/chloride-comparison
python3 tools/visual_layout.py /tmp/chloride-comparison/breakpoints.csv
python3 tools/visual_verify.py /tmp/chloride-comparison
```

Choose a new output location on each run. Add `--resume` to the second command to continue an interrupted capture at its original destination. The gallery's design-notes link expects this README alongside the generated files. Platform font rasterization, browser revisions, timing and local settings can alter pixels. Stored digests identify the supplied files.


To rerun the rebuilt-site comparison, start the project's [local preview](../project/README.md) on port 8787. Run the comparison from the repository root in a separate terminal.

```sh
python3 tools/visual_compare.py /tmp/new-interaction-report.json --port 8787
```

The comparison expects an unmodified build. Supply `--save /tmp/new-interaction-images` to retain fresh PNGs for side-by-side inspection. Exit the local server when done.
