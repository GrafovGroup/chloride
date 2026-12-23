"""Create a WHC upload from a new production build, with no private files."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import sys
import os
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import build


def package(destination):
    # Hosts use mtime for config reloads and conditional asset requests.
    stamp = time.localtime(int(os.environ.get("SOURCE_DATE_EPOCH", time.time())))[:6]
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "public"
        build(root, production=True)
        (root / "_redirects").unlink()
        (root / ".htaccess").write_bytes((HERE / "apache.conf").read_bytes())
        (root / "whc-404.php").write_bytes((HERE / "not-found.php").read_bytes())
        with ZipFile(destination, "x") as archive:
            for f in sorted(root.rglob("*")):
                if not f.is_file():
                    continue
                name = f.relative_to(root).as_posix()
                if f.is_symlink() or (
                    name not in {".htaccess", "whc-404.php"}
                    and f.suffix
                    not in {
                        ".html",
                        ".txt",
                        ".xml",
                        ".css",
                        ".js",
                        ".woff2",
                        ".svg",
                        ".webmanifest",
                        ".webp",
                        ".jpg",
                        ".ico",
                    }
                ):
                    raise ValueError(name)
                info = ZipInfo(name, stamp)
                info.external_attr = 0o100644 << 16
                archive.writestr(info, f.read_bytes(), compress_type=ZIP_DEFLATED)
        with ZipFile(destination) as archive:
            if archive.testzip():
                raise ValueError("ZIP verification failed")
            print(len(archive.namelist()), "files")
    digest = sha256(destination.read_bytes()).hexdigest()
    destination.with_suffix(".zip.sha256.local").write_text(f"{digest}  {destination.name}\n")
    print(digest, destination)


if __name__ == "__main__":
    package(Path(sys.argv[1]).resolve())
