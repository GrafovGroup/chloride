# Restoring Chloride.ca

Keep a pristine master and work from a copy. Use an ordinary filesystem with long filename support. If a path contains spaces, quote it in the shell. The public archive, editable project, checks and prebuilt preview live in the same directory tree. Only the separate owner ZIP includes private recovery notes. Do not publish that ZIP or point a web server at its root.

## From GitHub

```sh
git clone https://github.com/grafovgroup/chloride.git Chloride-restored
cd Chloride-restored
git rev-parse HEAD
git fsck --full
shasum -a 256 -c SHA256SUMS
```

Use the recorded commit for an exact repeat. All required files are regular Git objects. No Git LFS server, submodules, package registry or original deployment is needed.

## From the owner ZIP

Verify the external ZIP digest against the private recovery report. Use a new directory for each restore. Standard extraction works. From the folder containing the backup and its sidecar, use these commands on macOS.

```sh
shasum -a 256 -c Chloride.ca-Recovery-2026-12-17.zip.sha256.local
unzip -q Chloride.ca-Recovery-2026-12-17.zip -d Chloride-restored
cd Chloride-restored
shasum -a 256 -c PACKAGE-SHA256.txt
shasum -a 256 -c SHA256SUMS
```

Linux users can use `sha256sum -c`. The package manifest covers the entire extracted payload, including private notes, except its own file. SHA256SUMS covers the Git files except itself. Keep an additional verified copy on different storage. Restrict access to the ZIP and extraction folder. ZIP compression provides no encryption.

## Rebuild and test

Run in the restored root. All standard tests and builds use Python 3.9+ and the bundled files. A new or empty output directory prevents stale pages masking a failure.

```sh
python3 tools/verify.py
python3 tools/content_verify.py
python3 project/build.py clean-export
python3 tools/verify.py --export clean-export
python3 project/serve.py clean-export 8787
```

The first verifier creates and checks its own disposable build, starts a temporary loopback server and exits. The final preview stays up until Ctrl+C. Visit [English](http://127.0.0.1:8787/), [French](http://127.0.0.1:8787/fr), [a guide](http://127.0.0.1:8787/guides/ice-melt-coverage), [a French city](http://127.0.0.1:8787/fr/villes/toronto) and [a preselected quote](http://127.0.0.1:8787/request-a-quote?product=magnesium-chloride#quote-form). The preview never delivers a quote. Do not enter real customer information. The included export can also be served immediately. Do not double-click website pages or use a server that forces directory slashes.

For a standalone editing folder copy just [project](../project/). Its local README explains shared templates, navigation data, body HTML, head elements, schema and changing assets. Edit the two languages independently. The search exports are evidence and reusable data. They are not a second source that overwrites your edits. The checks expect the unedited baseline and should be run before modifications. Use a new output directory after each edit.

## Recovery from the archive layer

If editable page files are damaged, recover the Git or ZIP versions first. The optional [importer](../tools/extract_project.py) can also reconstruct pages, assets, routes, schema and menus from the captured site and browser data. It reuses the handwritten controls, builder, server and layout scaffold in the saved project. It never runs the captured JavaScript. Use a separate output path.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements.txt
.venv/bin/python tools/extract_project.py imported-project
python3 imported-project/build.py imported-export
python3 tools/verify.py --export imported-export
```

The packages above are optional and only for advanced evidence checks or reimport. See [verification](VERIFICATION.md) for browser checks. The old host is unnecessary. The only tools that can request production resources are the explicit live capture and recheck tools listed in [capture notes](CAPTURE.md). Preserve this snapshot intact. Recapture into another working area if authorized in the future.

## Before production

Consult [retirement gates](RETIREMENT.md), [integration requirements](../project/FORMS.md) and [routing and search migration](content/SEO-AEO.md). Use a proper production host. Keep lookup files, raw scripts, recovery notes and tests outside the web root. The local server intentionally sends a noindex header, the offline pages block network connections to APIs, and the forms explicitly simulate success. Those choices make the preview inappropriate for a production switch without further work.
