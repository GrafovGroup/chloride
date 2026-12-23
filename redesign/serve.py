"""Serve only a new, private preview. Even a release build cannot POST from here."""

from pathlib import Path
import sys
from urllib.parse import urlsplit
import json
from routes import legacy_images, resolve_image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "project"))
from serve import Site, PreviewServer


class Local(Site):
    def end_headers(self):
        self.send_header("Content-Security-Policy", "connect-src 'none'; form-action 'none'")
        super().end_headers()

    def serve(self, body):
        # Use the French 404 for missing French URLs, with a real 404 status.
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/_next/image" and not parsed.netloc:
            variant = resolve_image(parsed.query, self.server.variants)
            if variant:
                self.path = variant
        if (
            path.startswith("/fr/")
            and path not in self.server.redirects
            and not any(i.startswith(".") for i in path.split("/"))
        ):
            file = (self.server.root / path.lstrip("/")).resolve()
            if self.server.root in file.parents and not file.exists():
                data = (self.server.root / "fr/404.html").read_bytes()
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Robots-Tag", "noindex, nofollow")
                self.end_headers()
                if body:
                    self.wfile.write(data)
                return
        super().serve(body)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "preview"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8826
    if not all(
        (out / f).is_file() for f in ("index.html", "interface.js", "_redirects", "style.css", "inquiry.js")
    ):
        raise SystemExit("Build a new preview with redesign/build.py first.")
    with PreviewServer(("127.0.0.1", port), Local) as server:
        server.root = out
        server.verbose = False
        server.variants = legacy_images(out)
        rules = json.loads((HERE.parent / "project/redirects.json").read_text())
        server.redirects = {r["path"]: r for r in rules}
        print(f"Private preview http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
