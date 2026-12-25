#!/usr/bin/env python3
"""What OrbitAll could post on X and Bluesky at noon Eastern (see SOCIAL.md).

Prints, for one day: launches between that noon and the next noon (best first), launches
from the 24 hours before with their results, and news stories added in those 24 hours.

Usage: python3 scripts/social_queue.py [--date YYYY-MM-DD]
       python3 scripts/social_queue.py --count post.txt     (check a post's length)
"""

import argparse
import json
import re
from datetime import datetime, time, timedelta
from pathlib import Path

from newsletter_data import ET, ROOT, SITE, flag_emoji, score, when_et

ROUTINE = 2     # score below this = routine launch


def parse(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def x_length(text):
    """Length the way X counts it: links are 23, emoji are 2, flags are one emoji."""
    text = re.sub(r"https?://\S+", "x" * 23, text.strip())
    text = re.sub("[\U0001F1E6-\U0001F1FF]{2}", "xx", text).replace("\ufe0f", "")
    return sum(2 if ord(c) >= 0x2600 else 1 for c in text)


def day_word(l, noon):
    """The wording that is true for someone reading the post at noon Eastern."""
    dt = parse(l["net"]).astimezone(ET)
    if dt.date() == noon.date():
        return "this afternoon" if dt.hour < 18 else "tonight"
    return "early tomorrow" if dt.hour < 7 else "tomorrow morning"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="day to post, Eastern time (default: today)")
    ap.add_argument("--count", help="text file holding one post")
    a = ap.parse_args()
    if a.count:
        n = x_length(Path(a.count).read_text("utf-8"))
        print(f"{n} characters on X: {'OK' if n <= 280 else 'TOO LONG, limit is 280'}")
        return

    day = datetime.strptime(a.date, "%Y-%m-%d").date() if a.date else datetime.now(ET).date()
    noon = datetime.combine(day, time(12), ET)
    after = datetime.combine(day + timedelta(days=1), time(12), ET)
    before = datetime.combine(day - timedelta(days=1), time(12), ET)
    data = json.loads((ROOT / "launches.json").read_text("utf-8"))
    dated = [l for l in data["launches"]
             if l.get("net") and l.get("precision") in ("Second", "Minute", "Hour")]

    print(f"NOON POST FOR {noon.strftime('%A %b')} {noon.day}, {noon.year}")
    print(f"Launch data last updated: {data['updated']}")

    print("\n=== LAUNCHING BEFORE THE NEXT NOON, best first ===")
    coming = sorted((l for l in dated if noon <= parse(l["net"]) < after), key=score, reverse=True)
    for l in coming:
        flags = " ".join(flag_emoji(c if isinstance(c, str) else c.get("code", "")) for c in l.get("flags") or [])
        kind = "routine" if score(l) < ROUTINE else "notable"
        print(f"\n{flags} {l['name']}  [{kind}]{'  CLASSIFIED' if l.get('classified') else ''}")
        print(f"  When: {when_et(l)} -> say \"{day_word(l, noon)}\" | Status: {l['status']}")
        print(f"  Why: {l.get('why') or l.get('description') or 'nothing on the site yet'}")
        print(f"  Stream listed: {'yes' if l.get('streams') else 'no'} | Link: {SITE}#{l['slug']}")
    if not coming:
        print("None.")

    print("\n=== LAST 24 HOURS, results ===")
    done = [l for l in dated if before <= parse(l["net"]) < noon]
    for l in done:
        print(f"- {l['name']} | {when_et(l)} | {l['status']} | {SITE}#{l['slug']}")
    if not done:
        print("None.")

    print("\n=== NEWS ADDED IN THE LAST 24 HOURS ===")
    found = False
    for f in sorted((ROOT / "news").glob("*.json")):
        s = json.loads(f.read_text("utf-8"))
        if s.get("added") and before <= parse(s["added"]) < noon:
            found = True
            page = "spacex/" if s["topic"] == "SpaceX" else "human-spaceflight/" if s["topic"] == "Human spaceflight" else "deep-space-news/"
            print(f"- [{s['topic']}] {s.get('mission', '')}: {s['summary']}")
            print(f"  Source: {s['articles'][0]['site']} {s['articles'][0]['url']} | Page: {SITE}{page}")
    if not found:
        print("None.")
    if noon.weekday() == 0:
        print("\nIt's Monday: also write the week-ahead post (scripts/newsletter_data.py --week-of "
              f"{day}).")


if __name__ == "__main__":
    main()
