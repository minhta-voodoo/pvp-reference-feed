#!/usr/bin/env python3
"""Replace data.json with the newest snapshot the Monday scan uploaded to Google Drive.

The scan can't push to this repo, so it uploads data-YYYY-MM-DD.json to a Drive
folder shared as "anyone with the link can view". This script picks the newest file
in that folder, checks it, and writes it over data.json for build.py to read.
If anything looks wrong it leaves the committed data.json in place.

Environment:
  DATA_FOLDER_ID  the Drive folder's id (required)

Standard library only.
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "data.json"
KEYS = ["game", "type", "status", "release", "publisher", "developer", "reference", "angle",
        "tags", "signal", "steam", "app_id", "found_via", "followers", "followers_checked",
        "prev_followers", "prev_checked", "starred", "added", "notion"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    folder = os.environ.get("DATA_FOLDER_ID")
    if not folder:
        sys.exit("DATA_FOLDER_ID is not set")
    page = get(f"https://drive.google.com/embeddedfolderview?id={folder}").decode("utf-8", "replace")
    files = re.findall(r'id="entry-([\w-]+)".*?flip-entry-title">\s*(data-(\d{4}-\d{2}-\d{2})\.json)\s*<', page, re.S)
    if not files:
        sys.exit("no data-YYYY-MM-DD.json files found in the Drive folder")
    file_id, name, _ = max(files, key=lambda f: f[2])
    rows = json.loads(get(f"https://drive.google.com/uc?export=download&id={file_id}&confirm=t"))

    old = json.loads(SNAPSHOT.read_text(encoding="utf-8")) if SNAPSHOT.exists() else []
    if not isinstance(rows, list) or not rows:
        sys.exit(f"{name}: not a non-empty list")
    bad = [i for i, r in enumerate(rows) if not isinstance(r, dict) or list(r) != KEYS]
    if bad:
        sys.exit(f"{name}: {len(bad)} rows don't have the expected keys (first: row {bad[0]})")
    if len(rows) < 0.9 * len(old):
        sys.exit(f"{name}: {len(rows)} rows, fewer than 90% of the committed {len(old)}")
    SNAPSHOT.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"data.json <- {name} ({len(rows)} rows; committed snapshot had {len(old)})")


if __name__ == "__main__":
    main()
