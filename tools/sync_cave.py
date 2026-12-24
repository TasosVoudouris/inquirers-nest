#!/usr/bin/env python3
"""Copy CryptoCave's catalog into the Nest.

Usage:  python3 tools/sync_cave.py                       (download https://tasosvoudouris.github.io/catalog.json)
        python3 tools/sync_cave.py path/to/catalog.json  (use a local file, e.g. CryptoCave's dist/catalog.json)

Writes  content/cryptocave.json, which tools/build.py reads.
Run it whenever CryptoCave publishes something new, then rebuild the Nest.
The home page also refreshes the latest CryptoCave articles in the browser,
so the snapshot only has to be fresh enough for search and the Library shelf.
"""
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://tasosvoudouris.github.io/catalog.json"
OUT = Path(__file__).resolve().parent.parent / "content" / "cryptocave.json"

src = sys.argv[1] if len(sys.argv) > 1 else URL
if src.startswith("http"):
    with urllib.request.urlopen(src, timeout=30) as r:
        data = json.load(r)
else:
    data = json.loads(Path(src).read_text(encoding="utf-8"))

if data.get("version") != 1 or "books" not in data or "articles" not in data:
    sys.exit(f"{src} does not look like a CryptoCave catalog (version 1)")

OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"{OUT.name}: {len(data['books'])} books, {len(data['articles'])} articles, "
      f"{len(data['series']['rootOfTrust']['parts'])} Root of Trust parts, generated {data['generated']}")
