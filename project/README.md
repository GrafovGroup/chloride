# Edit and rebuild Chloride.ca

This folder is a complete independent frontend. You can copy it to another computer. It needs Python 3.9 or later for the build or preview, and a modern browser. It uses no other packages, installer, network downloads, web framework, database, API key or original hosting account.

## Start locally

From inside this folder, choose a **new or empty** directory for each build.

```sh
python3 build.py ../my-preview
python3 serve.py ../my-preview 8787
```

Open [English](http://127.0.0.1:8787/) or [French](http://127.0.0.1:8787/fr). The server binds only to the loopback address. Stop it with Ctrl+C. The output uses site-root URLs, so opening an HTML file directly from disk will not resolve the assets. The server includes a noindex HTTP header for preview safety. The original SEO elements inside the pages remain intact.

**Use synthetic input only.** Both forms validate locally and show an offline result. Nothing is sent or retained by the application. Telephone links may open a dialler. Read [FORM and integration details](FORMS.md) before planning a relaunch.

## Where to edit

| File | Purpose |
| --- | --- |
| [routes.json](routes.json) | Every public path mapped to its language, folder and alternate route. |
| [English homepage](pages/en/_home/body.html) and [French homepage](pages/fr/_home/body.html) | Page-specific main content. For other pages use the path below `pages/en/` or the part after `/fr/` below `pages/fr/`. |
| `head.html` in each page folder | SEO, cards, canonical, hreflang, manifest and image preloads. |
| `structured.json` in each page folder | Editable JSON-LD blocks, one per source script, rendered automatically at build time. |
| [Layout](templates/layout.html), [English header](templates/header.en.html), [French header](templates/header.fr.html), [English footer](templates/footer.en.html), [French footer](templates/footer.fr.html) | Shared HTML. The builder fills the uppercase double-brace fields. The footer includes the floating call and quote strip. |
| [English menu](content/navigation.en.json) and [French menu](content/navigation.fr.json) | Labels, sublabels, images, alt text, paths, selector slugs, localized product names and temperature details for interactive controls. |
| [Browser interactions](interface.js) and [form simulation](forms.js) | Dropdowns, touch menus, Escape, FAQ panels, hero selection, sticky call strip, card effects, quote presets, validation and simulation. |
| [Assets](assets/) | Original images, local responsive variants, icons, CSS, 27 local font files, manifest, robots, sitemap and llms.txt. |
| [Adjustments](adjustments.css) | Preview safeguards and small changes for clipping at intermediate and very narrow widths. Add overrides here to leave the original compressed stylesheet intact. |
| [Redirects](redirects.json) and [404](templates/404.html) | Paths, HTTP status codes and destinations plus the captured missing-page layout without runtime scripts. |

For example, edit a product in [English](pages/en/products/calcium-chloride/body.html) and [French](pages/fr/produits/chlorure-de-calcium/body.html). Update each page’s metadata and structured data to match. If a product name changes, check both menu files, the homepage selector, both quote form option lists and the shared footer. Rebuild to another directory and compare the two languages, including their quote presets. Review repeated mentions in city pages and FAQs. Source HTML is trusted editable markup, so escape text and review new scripts and links before building.

For a new page pair, copy the three files for a similar page in each language. Add both routes with their counterpart paths. Adapt the metadata, JSON-LD, IDs, links, sitemap and other discovery files. Update the applicable navigation and redirect entries. An edited copy is separate from the archival exports and verification baseline.

## How this corresponds to the capture

- The build emits one `index.html` per page, including each language root, and regular local files. Canonical URLs, social images, JSON-LD identifiers, hreflang and discovery documents intentionally retain production addresses as data. Rendering does not fetch those addresses.
- The original application streamed React content through HTML placeholders. These are resolved directly into the main element. Shared markup is factored out. Comments, serialized hydration data, executable source scripts, script preloads and Next-specific sizing metadata are omitted. Browser navigation uses ordinary document loads. Original CSS and fonts work unchanged at `/_next/static/` without a Next server.
- Original photos and map are under `assets/images/`. The static paths `/resized/{width}/images/…` serve the captured browser-negotiated WebP bytes for the 15 observed or configured widths. No server image transformation is involved. The alternate JPEG representations from a generic HTTP client remain separately in the archive. The project’s image links, srcsets and preloads all use local URLs.
- The original header switches to the corresponding language route. The footer switches to the other homepage. The French footer keeps its original English product labels. Continue links preserve the product query and quote fragment. The original server’s analytics, experimental overrides, attribution storage and form delivery are deliberately absent. Escape also closes the mobile menu. Form labels are associated with inputs and a simulation notice appears while editing.
- At 390 and 1440 CSS pixels the original layout rules remain in force. At widths up to 360 the logo gap is smaller. To keep the quote link in view, desktop header spacing contracts at 1024–1180, with further French header rules through 1380 and at 1536–1640. The French homepage heading scales down at 1024–1360 to prevent the adjacent specification card being cut off. Remove these rules in `adjustments.css` to study the original clipping.
- The preview handles original slashless addresses, the 177 captured trailing-slash redirects, query strings and a 404 status for missing addresses. A production host must serve `/path/index.html` internally for `/path`, redirect `/path/` to `/path` using 308, preserve the query, and return the 404 page with its HTTP status. The export includes `_redirects` as a rule list. Check syntax and routing precedence for the intended host. Disable conflicting directory redirects that force a trailing slash. Production domain, TLS, www and mail routing remain external responsibilities.
- The public Next.js build, server-side code, private data and environment are not inputs to this generator. In the full repository, `tools/extract_project.py` can regenerate a separate starting copy from saved public pages and images plus these handcrafted controls and build tools. Only this optional import requires the Python `json5` package. The file `templates/layout-suffix.html` supplies the importer's scaffold. Edit `templates/layout.html` for regular builds.

Keep a pristine copy under version control. Never expose the source directory or recovery notes as a public web root. A live rollout also requires a replacement delivery system, updated security policy, indexing checks, privacy review and tested production hosting.
