# Chloride.ca production release

[English homepage](https://chloride.ca/) · [French homepage](https://chloride.ca/fr) · [Contact](https://chloride.ca/contact) · [Request a quote](https://chloride.ca/request-a-quote) · [Sitemap](https://chloride.ca/sitemap.xml)

The December 23, 2026 release serves 178 HTML pages at their existing paths. [Edit the site](../README.md) or [review its layouts](../review/index.html) after cloning. Use the repository root for the commands below. The historical capture and the original-style reconstruction are independent of this release. The root README and root SHA256SUMS describe that historical project.

## Rebuild

Use Python 3.9 or later. Choose unused output paths. Packaging starts from a new production build and never contacts the live site.

```sh
python3 -B redesign/build.py redesign/release --production
(cd redesign/release && shasum -a 256 -c ../verification/release.sha256)
python3 -B redesign/hosting/package.py Chloride.ca-WHC-production.zip
shasum -a 256 -c Chloride.ca-WHC-production.zip.sha256.local
python3 -B redesign/tests/whc.py Chloride.ca-WHC-production.zip
```

The Apache test uses an unprivileged local Apache 2.4 installation with TLS modules and OpenSSL. The production build contains 1,459 files including a host-neutral redirect list. The ZIP replaces that list with one root `.htaccess` and adds one small PHP error handler. Its [1,460 file hashes](../verification/whc.sha256) cover each deployed file. ZIP timestamps vary between builds to support changed file detection. To compare the extracted contents of a clean build on this Mac, run the following commands.

```sh
mkdir whc-extracted
unzip -q Chloride.ca-WHC-production.zip -d whc-extracted
(cd whc-extracted && shasum -a 256 -c ../redesign/verification/whc.sha256)
```

To reproduce the December 23 package with both phone formats in the header on a compatible Python and zlib installation, prefix the packaging command with `TZ=UTC SOURCE_DATE_EPOCH=1798026610`. The ZIP SHA-256 is `54907bb73eadf120a85f5543879df2d9b116ac360c89030d099dc511cf99cffa`. Use a new timestamp for edited releases.

After intentional edits, review the changed pages and update the release manifests. Use the default build for local review. The production ZIP accepts genuine enquiries. It contains no administrator tools, archived scripts, account credentials or private recovery material.

## Server behaviour

- Use a dedicated web root. Extract only the upload package there, including the hidden root file. Keep the ZIP, source, logs, backups and recovery files outside the public directory. Preserve the host's certificate validation files.
- The web server sends HTTP and www requests to the HTTPS apex. Canonical paths serve their own index internally. Permanent 308 redirects remove trailing slashes and explicit index filenames. Query strings survive normalization.
- The root rules cover the [archived image requests](../verification/legacy-images.tsv). They map known local path patterns to saved WebP variants. There is no external image fetch or running Next.js service.
- Use a single set of rewrite rules. A separate French directory override caused intermittent slash redirects at `/fr` on LiteSpeed. The host-specific [error handler](not-found.php) serves one of two fixed HTML files with status 404. Ordinary pages and forms require no PHP logic. The Apache fallback works without PHP. Test missing pages on the actual host as part of each release.
- Both language versions of the contact and quotation forms use the supplied Formspree endpoint. Delivery requires the Formspree account, a permitted domain and an active recipient. The previous application endpoint has been retired in this build. After launch, the designated inbox received one contact and one quote notification in each language.
- Confirm a trusted certificate for both hostnames and preserve existing mail records when changing hosts. Use the account owner's private cutover notes for rollback. Neither the DNS account nor a fixed server address is needed for local builds.

## Live verification

The following optional checks make only GET requests to the live site. Run them from the same checkout used to build `redesign/release`. The full comparison reads all resources and the legacy image requests. Use the smaller check for routine spot tests.

```sh
python3 -B redesign/tests/hosted.py --smoke
python3 -B redesign/tests/hosted.py --full
```

Both homepage languages, the product filter, preselected calcium chloride quotation, English-to-French product transfer, mobile navigation and both contact pages were checked in a browser. Search indexing was enabled. See the [release verification](../verification/README.md) for offline tests and the deployment results. Search rankings, stock, pricing and business claims require independent operational checks.
