#!/usr/bin/env python3
"""Loopback-only preview for a fresh static build. No submission endpoints."""
import argparse
import json
import mimetypes
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


class PreviewServer(ThreadingHTTPServer):
    request_queue_size = 128


class Site(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions = {".html": "text/html; charset=utf-8", ".txt": "text/plain; charset=utf-8",
                  ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                  ".xml": "application/xml", ".webmanifest": "application/manifest+json",
                  ".webp": "image/webp", ".woff2": "font/woff2", ".ico": "image/x-icon",
                  ".svg": "image/svg+xml"}

    def do_GET(self):
        self.serve(True)

    def do_HEAD(self):
        self.serve(False)

    def serve(self, body):
        url = urlsplit(self.path)
        path = unquote(url.path)
        if url.netloc or not path.startswith("/") or "\\" in path or any(ord(c) < 32 for c in path):
            self.send_error(400)
            return
        if any(segment.startswith(".") for segment in path.split("/")):
            self.send_error(404)
            return
        if path in self.server.redirects:
            rule = self.server.redirects[path]
            target = rule["target"]
            if url.query and "?" not in target:
                target += "?" + url.query
            self.send_response(rule["status"])
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        root = self.server.root
        source = root / path.lstrip("/")
        if source.is_dir():
            source = source / "index.html"
        status = 200
        if path.endswith("/index.html") or not source.is_file() or root not in source.resolve().parents:
            status, source = 404, root / "404.html"
            if not source.is_file():
                self.send_error(404)
                return
        mime = self.extensions.get(source.suffix) or mimetypes.guess_type(str(source))[0] or "application/octet-stream"
        with source.open("rb") as file:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(source.stat().st_size))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if body:
                try:
                    shutil.copyfileobj(file, self.wfile)
                except (ConnectionResetError, BrokenPipeError):
                    pass

    def log_message(self, fmt, *args):
        if self.server.verbose:
            super().log_message(fmt, *args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="A directory built with build.py")
    parser.add_argument("port", type=int, nargs="?", default=8787)
    parser.add_argument("--verbose", action="store_true", help="Print HTTP access logs (may contain query strings)")
    args = parser.parse_args()
    root = args.destination.resolve()
    if not all((root / file).is_file() for file in ("index.html", "interface.js", "_redirects")):
        parser.error("Supply the output directory of build.py")
    with PreviewServer(("127.0.0.1", args.port), Site) as server:
        server.root = root
        server.verbose = args.verbose
        server.redirects = {r["path"]: r for r in json.loads(Path(__file__).with_name("redirects.json").read_text("utf-8"))}
        print(f"Preview on http://127.0.0.1:{server.server_port}/  (Ctrl+C stops it)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
