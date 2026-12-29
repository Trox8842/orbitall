#!/usr/bin/env python3
"""What OrbitAll could post on X and Bluesky at noon Eastern (see SOCIAL.md).

Prints, for one day: launches between that noon and the next noon (best first), launches
from the 24 hours before with their results, and news stories added in those 24 hours.

Usage: python3 scripts/social_queue.py [--date YYYY-MM-DD]
       python3 scripts/social_queue.py --evening [--date YYYY-MM-DD]   (only what changed since noon)
       python3 scripts/social_queue.py --log-launch SLUG    (after writing a result post)
       python3 scripts/social_queue.py --count post.txt     (check a post's length)
"""

import argparse
import json
import re
import subprocess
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


def print_news(start, end):
    """News and Future of Space stories added between two times, with the page each one is on."""
    used = {e["slug"]: e["date"] for e in json.loads((ROOT / "social_log.json").read_text("utf-8"))}
    pages = {"SpaceX": "spacex/", "Human spaceflight": "human-spaceflight/"}
    found = False
    for f in [*sorted((ROOT / "news").glob("*.json")), *sorted((ROOT / "futures").glob("*.json"))]:
        s = json.loads(f.read_text("utf-8"))
        if s.get("added") and start <= parse(s["added"]) < end:
            found = True
            topic = s.get("topic") or s.get("category") or ""
            page = "future-of-space/" if f.parent.name == "futures" else pages.get(topic, "deep-space-news/")
            slug = f.stem[11:]
            note = f"  ALREADY POSTED {used[slug]}" if slug in used else ""
            print(f"- [{topic}] {s.get('mission') or s.get('project') or ''}: {s['summary']}{note}")
            print(f"  Source: {s['articles'][0]['site']} {s['articles'][0]['url']} | Page: {SITE}{page}{f.stem}/ | Slug: {slug}")
    if not found:
        print("None.")


def final(l):
    return l["status"].startswith("Launch Success") or "Failure" in l["status"]


def launches_at(moment):
    """launches.json as it was at an earlier time, from the git history: {id: launch}, or None."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if git("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        git("fetch", "--quiet", "--unshallow")
    commit = git("rev-list", "-1", f"--before={moment.isoformat()}", "HEAD", "--", "launches.json").stdout.strip()
    old = git("show", f"{commit}:launches.json") if commit else None
    return {l["id"]: l for l in json.loads(old.stdout)["launches"]} if old and old.returncode == 0 else None


def evening(day):
    """What is new since the noon posts: results, moved launches, launches added since, and news."""
    noon = datetime.combine(day, time(12), ET)
    now = min(datetime.now(ET), datetime.combine(day, time(23, 59), ET))
    after = noon + timedelta(days=1)
    data = json.loads((ROOT / "launches.json").read_text("utf-8"))
    old = launches_at(noon - timedelta(minutes=30))
    print(f"EVENING POSTS FOR {day:%A %b} {day.day}, {day.year}: only what changed since noon")
    print(f"Launch data last updated: {data['updated']}")
    if old is None:
        print("CHECK: the noon launch list could not be read, so nothing can be compared. Don't guess what changed.")
        return
    timed = ("Second", "Minute", "Hour")
    results, moved, added = [], [], []
    for l in data["launches"]:
        o = old.get(l["id"])
        net = parse(l["net"]) if l.get("net") else None
        if net and final(l) and not (o and final(o)) and noon - timedelta(days=1) <= net <= now:
            results.append(l)
        elif not final(l):
            was = parse(o["net"]) if o and o.get("net") and o.get("precision") in timed else None
            soon = net and l.get("precision") in timed and now <= net < after
            if was and noon <= was < after:
                if not net or l.get("precision") not in timed or abs(net - was) >= timedelta(minutes=10) or l["status"] != o["status"]:
                    moved.append((l, o))
            elif soon:
                added.append(l)

    def show(l, extra=""):
        flags = " ".join(flag_emoji(c if isinstance(c, str) else c.get("code", "")) for c in l.get("flags") or [])
        kind = "routine" if score(l) < ROUTINE else "notable"
        print(f"\n{flags} {l['name']}  [{kind}]{'  CLASSIFIED' if l.get('classified') else ''}")
        print(f"  When: {when_et(l)} | Status: {l['status']}{extra}")
        print(f"  Why: {l.get('why') or l.get('description') or 'nothing on the site yet'}")
        print(f"  Stream listed: {'yes' if l.get('streams') else 'no'} | Link: {SITE}#{l['slug']}")
        print("  Picture: Rocket liftoff (images/social/rocket-liftoff.jpg)")

    for title, rows in (("RESULTS SINCE NOON", results), ("MOVED OR CHANGED SINCE NOON", moved),
                        ("NEW SINCE NOON, launching before the next noon", added)):
        print(f"\n=== {title} ===")
        for r in rows:
            show(r[0], f" | At noon: {when_et(r[1])}, {r[1]['status']}") if isinstance(r, tuple) else show(r)
        if not rows:
            print("None.")
    print("\n=== NEWS ADDED SINCE NOON ===")
    print_news(noon, now)


def log_launch(slug):
    """Remember that a launch result was posted, so the next noon posts don't repeat it."""
    if slug not in {l["slug"] for l in json.loads((ROOT / "launches.json").read_text("utf-8"))["launches"]}:
        raise SystemExit(f"No launch called {slug}")
    path = ROOT / "social_log.json"
    log = [e for e in json.loads(path.read_text("utf-8")) if e["slug"] != f"launch:{slug}"]
    log.append({"slug": f"launch:{slug}", "date": f"{datetime.now(ET):%Y-%m-%d}"})
    path.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Logged the result of {slug}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="day to post, Eastern time (default: today)")
    ap.add_argument("--count", help="text file holding one post")
    ap.add_argument("--evening", action="store_true", help="only what changed since the noon posts")
    ap.add_argument("--log-launch", metavar="SLUG", help="remember that this launch's result was posted")
    a = ap.parse_args()
    if a.log_launch:
        return log_launch(a.log_launch)
    if a.count:
        text = Path(a.count).read_text("utf-8")
        n = x_length(text)
        # Owner's rule (Dec 28, 2026), see "Never talk down to readers" in ARTICLES.md.
        bad = re.search(r"plain[- ](?:english|language)|explained simply|simply explained|in simple terms|for beginners|jargon[- ]free", text, re.I)
        if bad:
            print(f'FIX: take out "{bad[0]}". Never tell readers our writing is simple (ARTICLES.md).')
        print(f"{n} characters on X: {'OK' if n <= 280 else 'TOO LONG, limit is 280'}")
        return

    day = datetime.strptime(a.date, "%Y-%m-%d").date() if a.date else datetime.now(ET).date()
    if a.evening:
        return evening(day)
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
        print("  Picture: Rocket liftoff (images/social/rocket-liftoff.jpg)")
    if not coming:
        print("None.")

    print("\n=== LAST 24 HOURS, results ===")
    done = [l for l in dated if before <= parse(l["net"]) < noon]
    posted = {e["slug"]: e["date"] for e in json.loads((ROOT / "social_log.json").read_text("utf-8"))}
    for l in done:
        slug = "launch:" + l["slug"]
        note = f" | RESULT ALREADY POSTED {posted[slug]}, don't repeat" if slug in posted else ""
        print(f"- {l['name']} | {when_et(l)} | {l['status']} | {SITE}#{l['slug']}{note}")
    if not done:
        print("None.")

    print("\n=== NEWS ADDED IN THE LAST 24 HOURS ===")
    print_news(before, noon)
    if noon.weekday() == 0:
        print("\nIt's Monday: also write the week-ahead post (scripts/newsletter_data.py --week-of "
              f"{day}).")


if __name__ == "__main__":
    main()
