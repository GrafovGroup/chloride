"""Verify every captured image optimizer request by HTTP status, type and SHA-256."""

from pathlib import Path
import sys
import json
import hashlib
from http.client import HTTPConnection
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[2]
conn = HTTPConnection("127.0.0.1", int(sys.argv[1]), timeout=15)
n = 0
for row in (root / "archive/webp.jsonl").read_text().splitlines():
    item = json.loads(row)
    target = urlsplit(item["url"])
    conn.request("GET", target.path + "?" + target.query)
    response = conn.getresponse()
    digest = hashlib.sha256(response.read()).hexdigest()
    assert response.status == 200 and response.getheader("Content-Type") == "image/webp"
    assert digest == item["sha256"], item["url"]
    n += 1
assert n == 1155
print(n, "legacy image responses with identical SHA-256")
conn.close()
