#!/usr/bin/env python3
"""Check every futures/*.json Future of Space story before it is published (see FUTURES.md).

Usage:
    python3 scripts/check_futures.py           # check all stories, list every problem
    python3 scripts/check_futures.py --recent  # list stories from the last 60 days (to avoid repeats)
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_news import photo_problems   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MAX_SUMMARY, MAX_WHY = 280, 200
NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.json$")


def parse(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def main():
    categories = {c["name"] for c in json.loads((ROOT / "futures_guides.json").read_text("utf-8"))["categories"]}
    now, problems, seen, stories = datetime.now(timezone.utc), [], {}, []
    for f in sorted((ROOT / "futures").glob("*.json")):
        try:
            s = json.loads(f.read_text("utf-8"))
        except Exception as err:
            problems.append(f"{f.name}: not valid JSON ({err})")
            continue
        stories.append((f.name, s))
        dt, summary, why = parse(s.get("date", "")), s.get("summary") or "", s.get("why") or ""
        arts = s.get("articles") or []
        checks = [
            (NAME.match(f.name), "file name must look like 2026-12-18-short-slug.json"),
            (dt and dt <= now + timedelta(days=1), "date must be an ISO time, not in the future"),
            (not dt or f.name.startswith(f"{dt:%Y-%m-%d}"), "file name should start with the story date"),
            (s.get("category") in categories, f"category must be one of: {', '.join(sorted(categories))}"),
            (0 < len(summary) <= MAX_SUMMARY, f"summary is {len(summary)} characters (1 to {MAX_SUMMARY})"),
            (0 < len(why) <= MAX_WHY, f"why is {len(why)} characters (1 to {MAX_WHY})"),
            (len(" ".join((s.get("headline") or "").split())) <= 90, "headline is over 90 characters"),
            (s.get("headline") or (s.get("added") or "") < "2026-12-29", "headline is empty (every story needs its own headline)"),
            (1 <= len(arts) <= 3, "needs 1 to 3 articles"),
            (parse(s.get("added", "")), "added must be an ISO time"),
        ]
        problems += [f"{f.name}: {msg}" for ok, msg in checks if not ok]
        if "photo" in s:
            problems += [f"{f.name}: photo {m}" for m in photo_problems(s["photo"])]
        for i, a in enumerate(arts, 1):
            url = a.get("url", "")
            if not url.startswith("https://") or not a.get("title") or not a.get("site"):
                problems.append(f"{f.name}: article {i} needs an https:// link, a title and a site name")
            if a.get("published") and not parse(a["published"]):
                problems.append(f"{f.name}: article {i} published date is not ISO format")
            if url in seen:
                problems.append(f"{f.name}: article {i} is already used in {seen[url]}")
            seen[url] = f.name
    if "--recent" in sys.argv:
        for name, s in reversed(stories):
            dt = parse(s.get("date", ""))
            if dt and dt >= now - timedelta(days=60):
                print(f"{dt:%Y-%m-%d} | {s.get('category')} | {s.get('project') or '-'} | {name}")
                for a in s.get("articles") or []:
                    print(f"    {a.get('url')}")
        return
    if problems:
        print("\n".join(problems))
        sys.exit(f"{len(problems)} problem(s) in {len(stories)} story file(s)")
    print(f"All {len(stories)} Future of Space stories look good.")


if __name__ == "__main__":
    main()
