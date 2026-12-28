#!/usr/bin/env python3
"""Check every news/*.json deep space story before it is published (see NEWS.md).

Usage:
    python3 scripts/check_news.py           # check all stories, list every problem
    python3 scripts/check_news.py --recent  # list stories from the last 30 days (to avoid repeats)
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEWS_DIR = ROOT / "news"
MAX_SUMMARY, MAX_BIG_PICTURE, MAX_HEADLINE = 280, 200, 90
TOPICS = {"Moon", "Mars", "Planets", "Asteroids & comets", "Sun", "Telescopes", "Deep space", "Exoplanets",
          "SpaceX", "Human spaceflight"}
NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.json$")


def parse(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def load():
    for f in sorted(NEWS_DIR.glob("*.json")):
        try:
            yield f, json.loads(f.read_text("utf-8")), None
        except Exception as err:
            yield f, None, err


def recent():
    since = datetime.now(timezone.utc) - timedelta(days=30)
    rows = []
    for f, s, err in load():
        dt = parse((s or {}).get("date", "")) if s else None
        if dt and dt >= since:
            rows.append((dt, f.name, s))
    rows.sort(reverse=True)
    if not rows:
        print("No stories in the last 30 days.")
    for dt, name, s in rows:
        print(f"{dt:%Y-%m-%d} | {s.get('topic', '')} | {s.get('mission', '') or '-'} | {name}")
        for a in s.get("articles") or []:
            print(f"    {a.get('url', '')}")


# Photo licenses OrbitAll may use (see PHOTOS.md). Never "non-commercial" (NC) or "no derivatives" (ND) licenses.
PHOTO_LICENSES = {"Public domain", "CC0", "CC BY 2.0", "CC BY 3.0", "CC BY 4.0", "CC BY-SA 2.0", "CC BY-SA 3.0",
                  "CC BY-SA 3.0 IGO", "CC BY-SA 4.0"}


def photo_problems(ph):
    """Problems with a story's optional "photo" entry (an empty list if it is fine)."""
    if not isinstance(ph, dict):
        return ['must be an object with url, page, credit, license and alt']
    out = []
    if not (ph.get("url") or "").startswith("https://"):
        out.append("url must be the https:// address of the image file itself")
    if not (ph.get("page") or "").startswith("https://"):
        out.append("page must be the https:// page where the image and its license are shown")
    if not (ph.get("credit") or "").strip():
        out.append("needs a credit, as the source asks for it (e.g. NASA/JPL-Caltech)")
    if ph.get("license") not in PHOTO_LICENSES:
        out.append(f"license must be one of: {', '.join(sorted(PHOTO_LICENSES))}")
    alt = (ph.get("alt") or "").strip()
    if not alt or len(alt) > 150:
        out.append("alt must describe the picture in 1 to 150 characters")
    if len((ph.get("caption") or "")) > 200:
        out.append("caption is over 200 characters")
    return out


def check():
    problems, count, urls_seen = [], 0, {}
    now = datetime.now(timezone.utc)
    for f, s, err in load():
        count += 1
        name = f.name
        if err:
            problems.append(f"{name}: not valid JSON ({err})")
            continue
        if not NAME.match(name):
            problems.append(f"{name}: file name must look like 2026-12-18-short-slug.json")
        dt = parse(s.get("date", ""))
        if not dt:
            problems.append(f"{name}: date must be an ISO time")
        elif dt > now + timedelta(days=1):
            problems.append(f"{name}: date is in the future")
        elif not name.startswith(dt.strftime("%Y-%m-%d")):
            problems.append(f"{name}: file name should start with the story date {dt:%Y-%m-%d}")
        if s.get("topic") not in TOPICS:
            problems.append(f"{name}: topic must be one of: {', '.join(sorted(TOPICS))}")
        summary = (s.get("summary") or "").strip()
        if not summary:
            problems.append(f"{name}: summary is empty")
        elif len(summary) > MAX_SUMMARY:
            problems.append(f"{name}: summary is {len(summary)} characters (max {MAX_SUMMARY})")
        head = " ".join((s.get("headline") or "").split())
        if not head and (s.get("added") or "") >= "2026-12-29":
            problems.append(f"{name}: headline is empty (every story needs its own headline, see NEWS.md)")
        elif len(head) > MAX_HEADLINE:
            problems.append(f"{name}: headline is {len(head)} characters (max {MAX_HEADLINE})")
        if "photo" in s:
            problems += [f"{name}: photo {m}" for m in photo_problems(s["photo"])]
        big = (s.get("big_picture") or "").strip()
        if not big:
            problems.append(f"{name}: big_picture is empty (every story needs The Big Picture, see NEWS.md)")
        elif len(big) > MAX_BIG_PICTURE:
            problems.append(f"{name}: big_picture is {len(big)} characters (max {MAX_BIG_PICTURE})")
        arts = s.get("articles") or []
        if not 1 <= len(arts) <= 3:
            problems.append(f"{name}: needs 1 to 3 articles")
        for i, a in enumerate(arts, 1):
            url = a.get("url", "")
            if not url.startswith("https://"):
                problems.append(f"{name}: article {i} link must start with https://")
            if not a.get("title"):
                problems.append(f"{name}: article {i} has no title")
            if not a.get("site"):
                problems.append(f"{name}: article {i} has no site name")
            if a.get("published") and not parse(a["published"]):
                problems.append(f"{name}: article {i} published date is not ISO format")
            if url in urls_seen and urls_seen[url] != name:
                problems.append(f"{name}: article {i} is already used in {urls_seen[url]}")
            urls_seen.setdefault(url, name)
        if not parse(s.get("added", "")):
            problems.append(f"{name}: added must be an ISO time")
    if problems:
        print("\n".join(problems))
        sys.exit(f"{len(problems)} problem(s) in {count} news file(s)")
    print(f"All {count} news file(s) look good.")


if __name__ == "__main__":
    if not NEWS_DIR.exists():
        sys.exit("No news/ folder yet.")
    recent() if "--recent" in sys.argv else check()
