# Chloride.ca search and migration audit

**Retain all 178 original page paths and 89 translation pairs.** Every sitemap page returned 200, identifies itself as canonical and links reciprocally to its other language. All are reachable within two clicks from one of the two homepages through ordinary anchors. The capture also preserves a second hostname, alternate response representations, quote selections, redirects and missing-page responses.

This audit covers the public pages recorded December 17, 2026. It measures site structure, published claims and browser markup. It cannot establish historical search traffic, rankings, external citations, unpublished routes or how search engines indexed those pages.

[Search locally](lookup.html) · [Page inventory](pages.csv) · [Language pairs](language-pairs.csv) · [URL migration map](migration.csv) · [Observed issues](issues.csv) · [Count summary](summary.json) · [Content library](../../archive/content/README.md)

## Scope and navigation

| Page type | English | French | How visitors arrive |
| --- | ---: | ---: | --- |
| Home, company, contact, quote, FAQ, delivery and legal | 8 | 8 | Shared header, footer and calls to action |
| Directories | 5 | 5 | Products, applications, industries, guides and cities |
| Product details | 6 | 6 | Home cards, directory, related recommendations and city pages |
| Applications | 8 | 8 | Home cards, directory and related topic links |
| Industries | 6 | 6 | Industry directory and dropdown |
| Guide articles | 8 | 8 | Guides directory and related reading |
| Cities | 48 | 48 | City directory, interactive supply map and nearby city links |
| **Total** | **89** | **89** | **178 distinct page paths** |

The [anchor inventory](links.csv) records 7,933 occurrences in the original HTML after resolving streamed sections. There are 7,227 internal links to 180 URLs, all returning 200, plus 706 telephone links. The 180 internal URLs cover 178 base paths and the two default calcium quote selections. All 178 skip-link fragments and two quote-form fragments have unique targets. Telephone links were inspected without calling. Conditional menu links and the additional selector states are documented separately in the [browser data](../../archive/content/client/navigation.json) and [form handoff](../../project/FORMS.md).

Breadth-first traversal from both homepages puts two roots at depth zero, 52 pages at one click and 124 at two. No captured base page is orphaned. Every non-homepage has a link from another path. The [48 cities](cities.csv) per language cover ten provinces and Yukon. The service pages name all 13 provinces and territories. No separate city entry for Nunavut or Northwest Territories appears in the directory. The archive cannot identify pages absent from every discovery source.

## What to review before relaunch

| Finding in the preserved copy | Suggested production decision |
| --- | --- |
| All 12 product details label a body link **FAQ** but send visitors to the corresponding contact page. Both destinations work. | Decide whether to target the product accordion, use the general FAQ page or change the label. Preserve the original link in the reference copy. |
| Both header switches lead to the matching translation on all 178 pages. The footer switch always returns to the opposite homepage, losing page context on 176 paths. | Decide whether the footer should use the same pairs as the header. Test quote preset retention separately. |
| All 89 French footers use four English product names. In 42 of 48 French city pages, the second FAQ answer retains “rock salt”. The French service area list also retains English province names. | Review regional names, French grammar and product wording with a bilingual reviewer. Update visible copy, menus, alt text and schema together. |
| The French contact page gives `ventes@chloride.ca`. The English contact page and four legal pages give `sales@chloride.ca`. | Preserve both public addresses pending business confirmation. Verify the mailboxes, aliases and actual delivery route independently. A public email label does not establish a form recipient. |
| Both home FAQ sections describe routine rock-salt use to about −7 °C. The catalogue and cards say −9 °C. Documentation promises also vary between automatic and on-request delivery. | Have the business and qualified technical staff confirm approved product claims and documentation commitments before reusing them. |
| The four privacy and terms titles repeat the brand suffix. About, Contact and Quote each render two BreadcrumbList entries per language. | Review title composition. Use one consistent breadcrumb trail per page if simplifying the site after migration. |
| All 114 observed 404s contain English fallback text, including 44 requested under `/fr/`. | Consider a localized error page while preserving the real 404 status. |

The [issue inventory](issues.csv) records the path-specific checks and review candidates. Several can apply to one page. The [contact report](contacts.csv) shows the same telephone destination, `tel:18334024567`, across the entire site. The displayed mnemonic is `1-833-40-CHLOR`. The home Organization records give `+1-833-402-4567`.

## Metadata and search intent

All 178 pages contain a title, description, one H1, index/follow directives, social card fields and the public Google site-verification tag. The titles, descriptions and H1 values are each distinct across the 178 paths. There are 1,241 headings in total. Every canonical, Open Graph URL and locale agrees with the corresponding page, allowing for the root URL’s trailing slash. English and French declarations include themselves and each other, and all x-default references select the English page. The [page inventory](pages.csv) includes original metadata, page-level topics and inferred search intent alongside navigation depth and incoming page counts.

The same [1,200 × 630 social image](../../site/og-image.jpg) appears in both card systems on all pages, matching the declared dimensions. All 222 image elements have nonempty alt text. [Media associations](media.csv) preserve the original file, responsive sizes, image URL, alt text, loading setting and srcset for each occurrence.

The page families support different queries. These examples reflect the published titles, headings and site links. No ranking or search-volume estimates were used.

- **National purchasing.** The homepages address bulk and bagged supply in Canada. Product pages target supplier searches for the product names and cover grade, performance, packaging and quotation.
- **Use case and buyer.** Application pages cover de-icing, dust control, water treatment and specialized uses. Industry pages connect buyer groups such as municipalities and road contractors to relevant products.
- **Local delivery.** City headings combine chloride supply with the city and province. Service and Place markup accompanies local recommendations and logistics. Maintain nearby-city links and localized names even when the shared slug is English, such as `/fr/villes/quebec-city`.
- **Research and comparison.** Guides address material comparisons, spread rates, storage and handling. The application guidance tables, product specifications and FAQ answers supply shorter extracts for buyers.
- **Conversion and trust.** Contact, quote, about, privacy and terms pages carry business information, policies and enquiry forms. Preserve their exact paths when connecting a replacement backend.

## Answers and structured data

The [schema export](schema.csv) contains 595 parseable JSON-LD blocks. These include 182 BreadcrumbList, 150 FAQPage, 126 Service, 96 Place, 16 Article, 12 Product, ten ItemList, two Organization and one WebSite objects. The WebSite declaration is on the English homepage and names both locales. French homepage Organization and Service descriptions retain English copy. The [structured catalogue](../../archive/content/client/products.json) and [tables](tables.csv) carry the detailed product data.

**All 399 displayed accordion entries match their structured questions and answers** after normalizing visible whitespace, including answers that are initially collapsed. The [question inventory](questions.csv) keeps both forms side by side. The 212 English and 187 French pairs are distinct. Eight page pairs have different counts. The general FAQ has 23 English answers and six French answers. De-icing has four versus two, food-grade has three versus two, and five product pairs have five versus four. Rock salt has equal counts. Translation pairing records counterpart pages, without promising identical scope or sentence-by-sentence translations.

The 12 product Offer objects declare CAD, in-stock availability and tax exclusion without a numeric price. Preserve the quote-based model unless the business supplies approved prices. The 16 guide articles identify the organization as author and publisher. Publication dates were absent. Recover genuine dates from source records where possible. The checks here establish parseability and consistency with the visible copy. Rich-result eligibility and factual accuracy require separate review.

The original [robots instructions](../../site/robots.txt) allow general crawling and disallow `/api/` for the wildcard group. Named crawler groups have their own allow rules. The [sitemap](../../site/sitemap.xml) contains all 178 primary paths. The English [llms.txt](../../site/llms.txt) describes the supplier, products, delivery and quote path. The tested French and extended versions returned 404. Keep the public summaries consistent with the approved bilingual catalogue. Preserve the original access restrictions and handle API security at the server.

## Migration and redirects

The [migration map](migration.csv) covers all 2,711 primary HTTP observations. Columns distinguish captured status, observed destination and final response from future suggestions. The [alias comparison](aliases.csv) verifies all 202 additional successful HTML records against their base pages. The complete [manifest](../../archive/responses.jsonl) keeps the original response paths and byte digests. Separate [WebP](../../archive/webp.jsonl) and [React](../../archive/components.jsonl) inventories cover 1,535 additional representations. A separate [prefetch manifest](../../archive/prefetch.jsonl) reconciles 2,729 observed requests, including 108 server component segments. The search index covers the 4,246 main records and these 2,729 supplemental records. Repeated requests can return the same bytes. These records represent 178 pages.

1. **Preserve public paths.** Serve every sitemap URL with 200 at its current English or French path. The production host should resolve a slashless address internally to its index file. Preserve HTTPS, assets, icons, manifests, cards and discovery files. Keep preview and staging environments outside the public index.
2. **Retain redirects.** All 177 non-root trailing-slash checks returned 308 to the slashless path. The ten tested HTTP URLs returned 301 to HTTPS on their original hostname. Preserve paths and query strings. Test for conflicts with default directory redirects and avoid redirect loops.
3. **Decide on the second hostname.** HTTPS `www` currently serves duplicate content with apex canonicals. Its 178 page bodies and 12 quote-choice bodies are preserved separately under [archive/aliases](../../archive/aliases/). All match the corresponding unparameterized apex HTML. Consider a single 301 to the matching HTTPS apex address after reviewing inbound traffic and both host configurations. This proposal changes existing HTTPS behavior. Host redirects are a production setting.
4. **Keep interactive choices.** All 12 apex quote selections have their own bodies in [archive/queries](../../archive/queries/). The browser reads the English product slug even on French pages. Preserve `?product=` and `#quote-form` through navigation. The base quote URL remains canonical. Do not index each choice as a separate landing page.
5. **Retain meaningful errors.** The 114 missing addresses were discovery checks. None was an internal anchor destination. Of these, 54 tested opposite-language slugs and 12 short product paths have potential replacements in `review_only_candidate`. Before adding any redirect, confirm historic demand and equivalence. Keep other missing pages at 404 and avoid indiscriminate redirects to the homepage.
6. **Map legacy images.** The migrated site uses local `/resized/{width}/images/…` WebP files. For existing optimizer links, restrict server rewriting to the known source path, width and quality tuples in the migration map. Retain originals and fallback representations. Review cached links to old scripts without restoring tracking or depending on the original runtime.
7. **Validate before cutover.** Compare all routes, statuses, titles, page text, headings, links, fragments, hreflang, schema, cards, media and forms in staging. Remove the loopback preview's noindex header only on the approved public host. Confirm ownership of search verification tokens. Restore delivery and mail routes, review privacy statements against integrations, and perform authorized end-to-end form tests before retirement.
8. **Watch the transition.** Obtain historical URL, backlink, search and traffic reports from the owner if available. Compare them against the inventory. After an authorized cutover, submit the retained sitemap through verified accounts, inspect both hosts and languages, monitor 404s, canonical selection and form delivery, and retain a working rollback copy. The capture made no changes to production routing.
