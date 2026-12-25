#!/usr/bin/env python3
"""Check every briefings/*.json file before it is published (see BRIEFINGS.md).
Exits with an error listing every problem found."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_WHY = 300
ANGLES = {"impact", "coverage"}


def valid_time(s):
    if s == "":
        return True
    try:
        datetime.fromisoformat(s.replace("Z", "+00:00"))
        return True
    except Exception:
        return False


def main():
    known = {l["id"] for l in json.loads((ROOT / "launches.json").read_text("utf-8"))["launches"]}
    problems, count = [], 0
    for f in sorted((ROOT / "briefings").glob("*.json")):
        count += 1
        name = f.name
        try:
            b = json.loads(f.read_text("utf-8"))
        except Exception as err:
            problems.append(f"{name}: not valid JSON ({err})")
            continue
        lid = b.get("launch_id", "")
        if f.stem != lid:
            problems.append(f"{name}: file name must be the launch_id")
        if lid not in known:
            updated = b.get("updated") or ""
            if valid_time(updated) and updated and (datetime.now(timezone.utc) - datetime.fromisoformat(
                    updated.replace("Z", "+00:00"))).total_seconds() > 7200:
                continue                 # not from this run: a launch that has since left the site
            problems.append(f"{name}: launch_id is not in launches.json (typo?)")
        why = (b.get("why_it_matters") or "").strip()
        if not why:
            problems.append(f"{name}: why_it_matters is empty")
        elif len(why) > MAX_WHY:
            problems.append(f"{name}: why_it_matters is {len(why)} characters (max {MAX_WHY})")
        if not isinstance(b.get("classified", False), bool):
            problems.append(f"{name}: classified must be true or false")
        arts = b.get("articles") or []
        if len(arts) > 3:
            problems.append(f"{name}: more than 3 articles")
        urls = set()
        for i, a in enumerate(arts, 1):
            url = a.get("url", "")
            if not url.startswith("https://"):
                problems.append(f"{name}: article {i} link must start with https://")
            if url in urls:
                problems.append(f"{name}: article {i} is a duplicate")
            urls.add(url)
            if not a.get("title"):
                problems.append(f"{name}: article {i} has no title")
            if a.get("angle") not in ANGLES:
                problems.append(f"{name}: article {i} angle must be impact or coverage")
            if not valid_time(a.get("published", "")):
                problems.append(f"{name}: article {i} published date is not ISO format")
        for i, x in enumerate(b.get("landing") or [], 1):
            mins = x.get("minutes_after_liftoff")
            if not x.get("part"):
                problems.append(f"{name}: landing {i} needs a part (Booster, Ship)")
            if not x.get("result") and not isinstance(mins, (int, float)):
                problems.append(f"{name}: landing {i} needs minutes_after_liftoff (planned) or result (finished)")
            if not valid_time(x.get("time", "")):
                problems.append(f"{name}: landing {i} time is not ISO format")
        if not valid_time(b.get("updated", "x")):
            problems.append(f"{name}: updated must be an ISO time")
    if problems:
        print("\n".join(problems))
        sys.exit(f"{len(problems)} problem(s) in {count} briefing file(s)")
    print(f"All {count} briefing file(s) look good.")


if __name__ == "__main__":
    main()
