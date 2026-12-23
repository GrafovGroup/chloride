"""Map previously indexed Next image URLs to their captured WebP responses."""

from pathlib import Path
from urllib.parse import urlencode, parse_qs
import sys


def legacy_images(root):
    variants = {}
    for file in (root / "resized").glob("*/images/**/*.webp"):
        _, width, *relative = file.relative_to(root).parts
        variants[("/" + "/".join(relative), width, "75")] = "/" + file.relative_to(root).as_posix()
    return variants


def resolve_image(query, variants):
    params = parse_qs(query, keep_blank_values=True)
    if set(params) != {"w", "url", "q"} or any(len(p) != 1 for p in params.values()):
        return None
    return variants.get((params["url"][0], params["w"][0], params["q"][0]))


if __name__ == "__main__":
    # Optional tab-separated mapping for a production reverse proxy or CDN.
    for (url, w, q), local in sorted(legacy_images(Path(sys.argv[1])).items()):
        print("/_next/image?" + urlencode({"url": url, "w": w, "q": q}), local, sep="\t")
