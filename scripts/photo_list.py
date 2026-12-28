#!/usr/bin/env python3
"""Stories from the last 90 days (the ones with their own page) and whether each has a photo. See PHOTOS.md.

    python3 scripts/photo_list.py          # stories without a photo, newest first
    python3 scripts/photo_list.py --all    # every story, with its photo status
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAYS = 88          # story pages last 90 days; a photo for an older story is barely seen


def section(folder, topic):
    if folder == "futures":
        return "future-of-space"
    return {"Human spaceflight": "human-spaceflight", "SpaceX": "spacex"}.get(topic, "deep-space-news")


def main():
    show_all = "--all" in sys.argv
    since = datetime.now(timezone.utc) - timedelta(days=DAYS)
    rows = []
    for folder in ("news", "futures"):
        for f in (ROOT / folder).glob("*.json"):
            s = json.loads(f.read_text("utf-8"))
            date = datetime.fromisoformat(s["date"].replace("Z", "+00:00"))
            if date < since:
                continue
            topic = s.get("topic") or s.get("category") or ""
            page = f"{section(folder, topic)}/{f.stem}/"
            saved = (ROOT / page / "photo.jpg").exists()
            status = ("photo on site" if saved else "photo listed, not downloaded yet") if s.get("photo") else "no photo"
            if show_all or not s.get("photo"):
                rows.append((date, f"{date:%Y-%m-%d} | {topic} | {s.get('mission') or s.get('project') or '-'} | "
                                   f"{s.get('headline') or s['articles'][0]['title']}\n    {folder}/{f.name} | {status}"))
    rows.sort(reverse=True)
    print(f"{len(rows)} stor{'y' if len(rows) == 1 else 'ies'}" + ("" if show_all else " without a photo"))
    for _, line in rows:
        print(line)


if __name__ == "__main__":
    main()
