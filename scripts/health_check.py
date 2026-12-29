#!/usr/bin/env python3
"""Read-only health check of OrbitAll for the daily manager run (see MANAGER.md).

    python3 scripts/health_check.py            # last 24 hours
    python3 scripts/health_check.py --days 7   # the Sunday summary

Prints OK or CHECK lines. It changes nothing.
"""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from article_inbox import used_urls                  # noqa: E402
from build import opinion_filter                     # noqa: E402
from collect_articles import key, parse_date, set_aside, title_key  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
NOW = datetime.now(timezone.utc)


def load(name, empty):
    f = ROOT / name
    return json.loads(f.read_text("utf-8")) if f.exists() else empty


def stories(folder):
    return [(f.name, json.loads(f.read_text("utf-8"))) for f in sorted((ROOT / folder).glob("*.json"))]


def say(ok, text):
    print(f"{'OK   ' if ok else 'CHECK'} | {text}")


def hours(stamp):
    dt = parse_date(stamp)
    return (NOW - dt).total_seconds() / 3600 if dt else 9999


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=1)
    since = NOW - timedelta(days=ap.parse_args().days)

    launches = load("launches.json", {"launches": []})
    age = hours(launches.get("updated"))
    say(age < 4, f"launch data updated {age:.1f} hours ago (normally every hour)")
    inbox, log = load("article_inbox.json", {"sources": {}, "articles": []}), load("article_log.json", [])
    age = hours(inbox.get("checked"))
    say(age < 4, f"articles collected {age:.1f} hours ago (normally every hour)")
    down = [f"{n} ({hours(s['last_ok']) / 24:.0f} days)" if s["last_ok"] else f"{n} (never worked)"
            for n, s in inbox["sources"].items() if not s["ok"] and hours(s["last_ok"]) > 24]
    say(not down, "article sources down for over a day: " + (", ".join(down) or "none"))

    for script in ("check_news.py", "check_futures.py", "check_briefings.py", "article_inbox.py --check"):
        run = subprocess.run([sys.executable, "-B", *f"scripts/{script}".split()], cwd=ROOT, capture_output=True, text=True)
        lines = (run.stdout + run.stderr).strip().splitlines()
        say(run.returncode == 0, f"{script}: {lines[0] if run.returncode == 0 else ' / '.join(lines[:6])}")

    cfg, used, decided = load("article_sources.json", {}), used_urls(), {key(e["url"]) for e in log}
    waiting = [a for a in inbox["articles"] if key(a["url"]) not in used | decided and not set_aside(a, cfg)]
    old = [a for a in waiting if hours(a["found"]) > 24 * 8]
    say(not old, f"{len(waiting)} articles waiting for a decision, {len(old)} of them for more than 8 days")

    everything = stories("news") + stories("futures")
    is_opinion = opinion_filter(log)
    bad = [a["url"] for _, s in everything + stories("briefings") for a in s.get("articles") or []
           if is_opinion(a.get("title") or "", a["url"])]
    say(not bad, "linked articles that look like opinion: " + (", ".join(bad) or "none"))
    seen = Counter(title_key(s.get("headline") or s["articles"][0]["title"]) for _, s in everything if s.get("articles"))
    twice = [t for t, n in seen.items() if n > 1]
    say(not twice, "stories with the same headline: " + (", ".join(twice) or "none"))

    home = (ROOT / "index.html").read_text("utf-8")
    pages = re.findall(r"<loc>https://orbitallspace\.com/([^<]+)", (ROOT / "sitemap.xml").read_text("utf-8"))
    story = re.compile(r"/\d{4}-\d{2}-\d{2}-[a-z0-9-]+/$")    # story pages are linked from their section, not the home page
    missing = [p for p in pages if not story.search(p) and f'href="{p}"' not in home and f'href="/{p}"' not in home]
    say(not missing, "pages without a link on the home page: " + (", ".join(missing) or "none"))

    # Visitor count: each page needs both counters exactly once, and both must skip browsers that opened ?count=off.
    parts = {'gtag("config", "G-K107FGLV17"': 1, "static.cloudflareinsights.com/beacon.min.js": 1,
             'localStorage.getItem("orbitall-no-count") === "1") return;': 1, "if (skip) return;": 1}
    wrong = []
    for p in ["", *pages]:
        f = ROOT / p / "index.html" if not p.endswith(".html") else ROOT / p
        html = f.read_text("utf-8") if f.exists() else ""
        if any(html.count(text) != n for text, n in parts.items()):
            wrong.append(p or "home page")
    say(not wrong, "pages where the visitor counters are missing, doubled or not skipping our own visits: "
        + (", ".join(wrong) or "none"))

    # Owner's rule (Dec 28, 2026): never tell readers the writing is "plain English" or "explained simply".
    talk_down = re.compile(r"plain[- ](?:english|language)|explained simply|simply explained|in simple terms|for beginners|jargon[- ]free", re.I)
    found = []
    for p in ["", *pages]:
        f = ROOT / p / "index.html" if not p.endswith(".html") else ROOT / p
        if f.exists() and talk_down.search(f.read_text("utf-8")):
            found.append(p or "home page")
    for folder in ("news", "futures", "briefings"):
        found += [f"{folder}/{n}" for n, s in stories(folder) if talk_down.search(json.dumps(s, ensure_ascii=False))]
    say(not found, 'pages or stories that call our writing "plain English" or similar: ' + (", ".join(found) or "none"))

    print(f"\nADDED SINCE {since:%b %d %H:%M} UTC")
    fresh = [(n, s) for n, s in everything if (parse_date(s.get("added")) or since) > since]
    for name, s in fresh:
        print(f"  {s.get('topic') or s.get('category')} | {s.get('mission') or s.get('project') or '-'} | {s['summary'][:90]}...")
    links = [e for e in log if e["decision"] == "link" and (parse_date(e.get("decided")) or since) > since]
    briefs = [s for _, s in stories("briefings") if (parse_date(s.get("updated")) or since) > since]
    print(f"  {len(fresh)} stories, {len(links)} links, {len(briefs)} briefings")
    topics = Counter(s.get("topic") or s.get("category") for _, s in everything if hours(s["date"]) < 24 * 14)
    names = [*cfg_topics(), *topics]
    print("Stories in the last 14 days: " + ", ".join(f"{t} {topics[t]}" for t in dict.fromkeys(names)))


def cfg_topics():
    from article_inbox import all_topics
    return sorted(all_topics())


if __name__ == "__main__":
    main()
