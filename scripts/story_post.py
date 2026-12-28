#!/usr/bin/env python3
"""Pick a random story from the website for a post on X and Bluesky (see SOCIAL.md, template 6).

Usage:
    python3 scripts/story_post.py                  # pick a random story that hasn't been used yet
    python3 scripts/story_post.py --list           # every story that can be picked
    python3 scripts/story_post.py --check FILE     # does the post fit on X (280) and Bluesky (300)?
    python3 scripts/story_post.py --log SLUG       # remember that a story was used

Stories come from news/ and futures/, as long as they are still shown on the site. Used stories
are kept in social_log.json. When every story has been used, the oldest used ones come back.
Space defense stories are left out: weapons don't suit a light post with a question.
"""

import argparse
import json
import random
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from social_queue import x_length

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "social_log.json"
SITE = "https://orbitallspace.com/"
DAYS = 88                 # the site shows stories for 90 days; stop a little earlier
SKIP = {"Space defense"}
EMOJI = {"Moon": "🌙", "Mars": "🔴", "Planets": "🪐", "Exoplanets": "🪐", "Asteroids & comets": "☄️", "Sun": "☀️",
         "Telescopes": "🔭", "Deep space": "🛰️", "SpaceX": "🚀", "Human spaceflight": "🧑‍🚀", "Data centers in space": "🛰️",
         "Communications from space": "📡", "Moon Base and the lunar economy": "🌙",
         "Space junk and crowded orbits": "🛰️"}

# Post pictures in images/social/ (SOCIAL.md, template 6). Any other topic gets "Deep space".
PICTURES = {"Human spaceflight": ("Satellites and Earth", "satellites-earth"),
            "SpaceX": ("Rocket launch", "rocket-launch"), "Mars": ("Mars", "mars"), "Moon": ("Moon", "moon"),
            "Moon Base and the lunar economy": ("Moon", "moon"),
            "Data centers in space": ("Satellites and Earth", "satellites-earth"),
            "Communications from space": ("Satellites and Earth", "satellites-earth"),
            "Space junk and crowded orbits": ("Satellites and Earth", "satellites-earth")}


def load_log():
    return json.loads(LOG.read_text("utf-8")) if LOG.exists() else []


def stories():
    now, found = datetime.now(timezone.utc), []
    for folder in ("news", "futures"):
        for f in sorted((ROOT / folder).glob("*.json")):
            s = json.loads(f.read_text("utf-8"))
            date = datetime.fromisoformat(s["date"].replace("Z", "+00:00"))
            topic = s.get("topic") or s.get("category") or ""
            if topic in SKIP or not now - timedelta(days=DAYS) <= date <= now + timedelta(days=1):
                continue
            page = "future-of-space/" if folder == "futures" else "spacex/" if topic == "SpaceX" else "human-spaceflight/" if topic == "Human spaceflight" else "deep-space-news/"
            found.append({**s, "slug": f.stem[11:], "topic": topic, "when": date,
                          "link": f"{SITE}{page}{f.stem}/"})   # the story's own page (kept 90 days)
    return found


def available():
    every, used = stories(), {e["slug"]: e["date"] for e in load_log()}
    fresh = [s for s in every if s["slug"] not in used]
    if fresh:
        return fresh, False
    return sorted(every, key=lambda s: used[s["slug"]])[:max(1, len(every) // 2)], True


def show(s):
    print(f"SLUG: {s['slug']}")
    print(f"TOPIC: {s['topic']} | {s.get('mission') or s.get('project') or '-'} | EMOJI: {EMOJI.get(s['topic'], '🛰️')}")
    print(f"NEWS FROM: {s['when']:%b} {s['when'].day}, {s['when'].year}")
    print(f"SUMMARY: {s['summary']}")
    if s.get("why"):
        print(f"WHY IT MATTERS: {s['why']}")
    for a in s["articles"]:
        print(f"SOURCE: {a['title']} ({a['site']}) {a['url']}")
    print(f"LINK: {s['link']}")
    name, file = PICTURES.get(s["topic"], ("Deep space", "deep-space"))
    print(f"PICTURE: {name} (images/social/{file}.jpg)")


def bluesky_length(text):
    """The Bluesky app counts a link as its host plus at most 16 characters of the rest."""
    def short(m):
        host, _, rest = m.group(1).partition("/")
        return host + ("/" + rest if len(rest) < 15 else "x" * 16)
    return len(re.sub(r"https?://(\S+)", short, text).replace("\ufe0f", ""))


def check(path):
    text = Path(path).read_text("utf-8").strip()
    wide = x_length(text)
    blue = bluesky_length(text)
    print(f"X: {wide} of 280 | Bluesky: {blue} of 300")
    if wide > 280 or blue > 300:
        sys.exit("TOO LONG: shorten it")
    print("OK on both")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--check", metavar="FILE")
    ap.add_argument("--log", metavar="SLUG")
    args = ap.parse_args()
    if args.check:
        return check(args.check)
    if args.log:
        if args.log not in {s["slug"] for s in stories()}:
            sys.exit(f"No story called {args.log}")
        log = [e for e in load_log() if e["slug"] != args.log]
        log.append({"slug": args.log, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d")})
        LOG.write_text(json.dumps(log, indent=1) + "\n", "utf-8")
        return print(f"Logged {args.log}")
    pool, again = available()
    if not pool:
        sys.exit("No stories on the site to pick from.")
    if args.list:
        for s in pool:
            print(f"{s['when']:%Y-%m-%d} | {s['topic']} | {s['slug']}")
        return print(f"{len(pool)} to pick from" + (" (all used before)" if again else ""))
    if again:
        print("NOTE: every story has been used, so this one is a repeat. Write it differently.")
    show(random.SystemRandom().choice(pool))
    print(f"\n{len(pool) - 1} other stories left to pick from.")


if __name__ == "__main__":
    main()
