#!/usr/bin/env python3
"""Facts for the weekly newsletter (see NEWSLETTER.md).

Prints next week's launches (Monday to Sunday, Eastern time), ranked so the most
interesting come first, last week's results, and the deep space stories added to the site
in the week before the issue. Everything comes from launches.json, briefings/ and news/,
so the newsletter always matches the website.

Usage: python3 scripts/newsletter_data.py [--week-of YYYY-MM-DD]
"""

import argparse
import json
import re
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://orbitallspace.com/"
ET = ZoneInfo("America/New_York")
BIG = ["starship", "crew", "artemis", "dragon", "orion", "new glenn", "ariane", "isro",
       "gaganyaan", "moon", "lunar", "mars", "nasa", "esa", "jaxa", "h3", "vulcan", "sls"]
FINISHED_OK = {"success"}


def flag_emoji(code):
    code = code.upper()
    if len(code) != 2 or not code.isalpha():
        return ""
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code)


def when_et(l):
    dt = datetime.fromisoformat(l["net"].replace("Z", "+00:00")).astimezone(ET)
    p = l.get("precision") or ""
    day = dt.strftime("%a %b ") + str(dt.day)
    if p in ("Second", "Minute"):
        return f"{day}, {dt.strftime('%I:%M %p').lstrip('0')} ET"
    if p == "Hour":
        return f"{day}, around {dt.strftime('%I %p').lstrip('0')} ET"
    if p == "Day":
        return f"{day} (time not set yet)"
    return f"{dt.strftime('%B %Y')} (date not set yet)"


def own_briefing(l):
    f = ROOT / "briefings" / f"{l['id']}.json"
    return f.exists()


def score(l):
    """Higher = more interesting for readers. The writer still makes the final pick."""
    s = 0
    name = (l["name"] + " " + l.get("mission", "") + " " + l.get("provider", "")).lower()
    text = name + " " + (l.get("description") or "").lower()
    if own_briefing(l):
        s += 3
    if l.get("precision") in ("Second", "Minute", "Hour"):
        s += 2
    if any(re.search(rf"\b{re.escape(k)}\b", text) for k in BIG):
        s += 3
    if "unknown payload" in name or (l.get("description") or "").lower().startswith("details tbd"):
        s -= 3
    if l.get("streams"):
        s += 1
    if "starlink group" in name and "starship" not in name:
        s -= 3
    if l.get("classified"):
        s -= 1
    return s


def watch_link(l):
    for s in l.get("streams") or []:
        if s.get("official"):
            return s["url"]
    return (l.get("streams") or [{}])[0].get("url", "")


def describe(l, rank=None):
    flags = " ".join(flag_emoji(f["code"]) for f in l.get("flags") or [])
    lines = [f"{'#' + str(rank) + ' ' if rank else ''}{flags} {l['name']}".strip(),
             f"  When: {when_et(l)} | Status: {l.get('status', '')}"
             f"{' | CLASSIFIED MISSION' if l.get('classified') else ''}",
             f"  Rocket: {l.get('rocket', '')} by {l.get('provider', '')} | From: {l.get('location') or l.get('pad', '')}"]
    if l.get("why"):
        src = "own briefing" if own_briefing(l) else "shared note"
        lines.append(f"  Why it matters ({src}): {l['why']}")
    elif l.get("description"):
        lines.append(f"  Mission (no Why-it-matters yet): {l['description']}")
    w = watch_link(l)
    if w:
        lines.append(f"  Watch: {w}")
    lines.append(f"  On OrbitAll: {SITE}#{l['slug']}")
    return "\n".join(lines)


def deep_space_stories(start, end):
    """Stories added to the site from start up to end, newest news first."""
    def when(value):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    found = []
    for f in sorted((ROOT / "news").glob("*.json")):
        story = json.loads(f.read_text("utf-8"))
        if story.get("topic") == "Human spaceflight":
            continue                     # this list fills the "Deep space this week" section
        if start <= when(story.get("added") or story["date"]) < end:
            section = "spacex" if story.get("topic") == "SpaceX" else "deep-space-news"
            found.append({**story, "page": f"{SITE}{section}/{f.stem}/"})
    return sorted(found, key=lambda s: when(s["date"]), reverse=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week-of", help="Monday of the newsletter week (default: next Monday)")
    args = ap.parse_args()
    today = datetime.now(ET).date()
    monday = (date.fromisoformat(args.week_of) if args.week_of
              else today + timedelta(days=(7 - today.weekday()) % 7 or 7))
    start = datetime.combine(monday, datetime.min.time(), ET)
    end = start + timedelta(days=7)
    last_start = start - timedelta(days=7)

    data = json.loads((ROOT / "launches.json").read_text("utf-8"))
    launches = data["launches"]

    def net(l):
        return datetime.fromisoformat(l["net"].replace("Z", "+00:00"))

    week = [l for l in launches if l.get("net") and start <= net(l) < end
            and l.get("precision") in ("Second", "Minute", "Hour", "Day")]
    week.sort(key=lambda l: (-score(l), l["net"]))
    last = [l for l in launches if l.get("net") and last_start <= net(l) < start]
    last.sort(key=lambda l: l["net"])

    print(f"NEWSLETTER WEEK: Monday {monday.strftime('%b %d, %Y')} to Sunday "
          f"{(monday + timedelta(days=6)).strftime('%b %d, %Y')} (Eastern time)")
    print(f"Launch data last updated: {data.get('updated')}")
    print(f"\n=== NEXT WEEK: {len(week)} launches with a set date, best first ===\n")
    for i, l in enumerate(week, 1):
        print(describe(l, i))
        print()
    later = [l for l in launches if l.get("net") and start <= net(l) < end and l not in week]
    if later:
        print(f"(Also {len(later)} launch(es) this week without a firm date: "
              + "; ".join(l["name"] for l in later) + ")\n")
    print(f"=== LAST WEEK: {len(last)} launches ===\n")
    for l in last:
        flags = " ".join(flag_emoji(f["code"]) for f in l.get("flags") or [])
        ab = (l.get("status_abbrev") or "").lower()
        result = l.get("status", "") if ab not in ("go", "tbd", "tbc") else "result not confirmed yet"
        print(f"{flags} {l['name']} | {when_et(l)} | {result}"
              f"{' | classified' if l.get('classified') else ''}")
    ok = sum(1 for l in last if (l.get("status_abbrev") or "").lower() in FINISHED_OK)
    print(f"\nLast week: {ok} confirmed successful of {len(last)}.")

    # From the Sunday before, so a story added after last week's draft isn't missed.
    stories = deep_space_stories(last_start - timedelta(days=1), start)
    print(f"\n=== DEEP SPACE: {len(stories)} stories added since last week's draft, newest first ===\n")
    for s in stories:
        day = datetime.fromisoformat(s["date"].replace("Z", "+00:00")).astimezone(ET)
        print(f"{s['topic']} | {s.get('mission') or 'no single mission'} | news from {day.strftime('%a %b ')}{day.day}")
        print(f"  Summary: {s['summary']}")
        print(f"  On OrbitAll: {s['page']}")
        for a in s["articles"]:
            print(f"  Read: {a['title']} ({a['site']}) {a['url']}")
        print()
    print(f"All deep space news: {SITE}deep-space-news/")


if __name__ == "__main__":
    main()
