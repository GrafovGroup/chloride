"""Check the extracted WHC package on a private Apache 2.4 listener with TLS.

Run python3 -B redesign/tests/whc.py /path/to/production.zip as a regular user.
The harness follows the same loopback setup as CommercialDoors.ca.
"""

import json
import os
import shutil
import socket
import ssl
import subprocess
import sys
import time
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPSConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HOST = "chloride.ca"
LOCAL = "127.0.0.1"
ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as sock:
        sock.bind((LOCAL, 0))
        return sock.getsockname()[1]


@contextmanager
def apache(work, public):
    """Use ephemeral HTTP and HTTPS listeners and a temporary test certificate."""
    httpd = shutil.which("httpd") or shutil.which("apache2")
    if not httpd or os.geteuid() == 0:
        raise RuntimeError("Run as an unprivileged user with httpd or apache2 on PATH.")
    modules = next(
        p
        for p in map(
            Path, ("/usr/libexec/apache2", "/usr/lib/apache2/modules", "/usr/lib64/httpd/modules")
        )
        if p.is_dir()
    )
    mime = next(p for p in map(Path, ("/etc/apache2/mime.types", "/etc/mime.types")) if p.is_file())
    names = [
        "mpm_prefork",
        "unixd",
        "authz_core",
        "mime",
        "dir",
        "negotiation",
        "headers",
        "rewrite",
        "ssl",
        "filter",
        "deflate",
    ]
    loaded = "\n".join(
        f'LoadModule {name}_module "{modules}/mod_{name}.so"'
        for name in names
        if (modules / f"mod_{name}.so").is_file()
    )
    plain, tls = free_port(), free_port()
    while plain == tls:
        tls = free_port()
    subprocess.run(
        [
            "openssl",
            "req",
            "-newkey",
            "rsa:2048",
            "-x509",
            "-nodes",
            "-subj",
            "/CN=" + HOST,
            "-days",
            "1",
            "-keyout",
            "test.key",
            "-out",
            "test.pem",
        ],
        cwd=work,
        check=True,
        capture_output=True,
    )
    conf = work / "httpd.conf"
    conf.write_text(
        f"""ServerRoot "{work}"
{loaded}
DefaultRuntimeDir "{work}"
MaxKeepAliveRequests 5000
ServerName {HOST}
Listen {LOCAL}:{plain}
Listen {LOCAL}:{tls}
ErrorLog "{work}/error.log"
PidFile "{work}/server.pid"
TypesConfig "{mime}"
DocumentRoot "{public}"
<Directory "{public}">
    Options FollowSymLinks
    AllowOverride All
    Require all granted
</Directory>
<VirtualHost {LOCAL}:{tls}>
    ServerName {HOST}
    SSLEngine on
    SSLCertificateFile "{work}/test.pem"
    SSLCertificateKeyFile "{work}/test.key"
</VirtualHost>
""",
        encoding="utf-8",
    )
    process = subprocess.Popen([httpd, "-X", "-f", str(conf)], cwd=work)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Local Apache failed to start")
            try:
                with socket.create_connection((LOCAL, plain), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.05)
        else:
            raise RuntimeError("Local Apache timed out")
        context = ssl.create_default_context(cafile=str(work / "test.pem"))
        context.check_hostname = False  # Pin the test certificate on loopback.
        http = HTTPConnection(LOCAL, plain, timeout=15)
        https = HTTPSConnection(LOCAL, tls, context=context, timeout=15)
        try:
            yield http, https
        finally:
            http.close()
            https.close()
    except Exception:
        if (work / "error.log").exists():
            print((work / "error.log").read_text(encoding="utf-8")[-1500:], file=sys.stderr)
        raise
    finally:
        process.terminate()
        process.wait(timeout=10)


def check(root, plain, tls):
    def verify(path, expected, target=None, host=HOST, conn=tls):
        conn.request("GET", path, headers={"Host": host})
        res = conn.getresponse()
        body = res.read()
        assert res.status == expected, (host, path, res.status, res.getheader("Location"), body[:130])
        if expected in (308, 301):
            assert res.getheader("Location") == "https://" + HOST + target, (path, res.headers)
        elif target:
            assert body == (root / target).read_bytes(), (path, target, body[:150])
            if target.endswith(".webp"):
                assert res.getheader("Content-Type") == "image/webp"
            assert not res.getheader("X-Robots-Tag")

    routes = json.loads((ROOT / "project/routes.json").read_text())
    for path in routes:
        f = (path.strip("/") + "/index.html").lstrip("/")
        verify(path, 200, f)
        verify("/" + f, 308, path)
        if path != "/":
            verify(path + "/?a=b", 308, path + "?a=b")
    for conn, host in [(plain, HOST), (plain, "www." + HOST), (tls, "www." + HOST)]:
        tls.close()
        plain.close()
        verify("/fr?x=1", 301, "/fr?x=1", host, conn)
        verify("/contact/", 308, "/contact", host, conn)
    verify("/request-a-quote?product=rock-salt", 200, "request-a-quote/index.html")
    for path in (
        "/api/contact",
        "/no-such-page",
        "/.htaccess",
        "/secret.zip",
        "/404.html",
        "/_next/image?url=https://example.org&w=32&q=75",
        "/fr/inconnue",
        "/fr/404.html",
    ):
        verify(path, 404, "fr/404.html" if path.startswith("/fr/") else "404.html")
    for f in root.rglob("*"):
        if f.is_file() and f.name not in (".htaccess", "whc-404.php") and f.suffix != ".html":
            rel = f.relative_to(root).as_posix()
            verify("/" + rel, 200, rel)
    images = (ROOT / "redesign/verification/legacy-images.tsv").read_text().splitlines()
    for row in images:
        path, rel = row.split("\t")
        verify(path, 200, rel[1:])
    print(len(routes), "routes,", len(images), "legacy images, assets, redirects, 404s and TLS passed")


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        public = work / "public"
        with ZipFile(sys.argv[1]) as archive:
            archive.extractall(public)
        with apache(work, public) as connections:
            check(public, *connections)
