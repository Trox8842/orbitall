#!/usr/bin/env python3
"""Fetch upcoming launches from Launch Library 2 and write them into index.html.

The launch cards are written into the HTML itself, so search engines can read
them without running JavaScript. A GitHub Action runs this a few times a day.

Usage:
    python scripts/build.py                     # fetch live data
    python scripts/build.py --from-file x.json  # use a saved API response (testing)

If the fetch fails, nothing is changed and the site keeps its last good data.
Uses only the Python standard library.
"""

import argparse
import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# ---- Settings ---------------------------------------------------------------
SITE_URL = "https://trox8842.github.io/orbitall/"   # change if you add a custom domain
API_URL = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=25&mode=normal"
USER_AGENT = "OrbitAll/1.0 (+https://github.com/Trox8842/orbitall)"
MAX_DESCRIPTION = 260

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
DATA_FILE = ROOT / "launches.json"
SITEMAP = ROOT / "sitemap.xml"

# Precision names from Launch Library 2 that mean "the time is known"
EXACT = {"Second", "Minute"}
NEAR_EXACT = {"Hour"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def esc(value):
    return html.escape(str(value or ""), quote=True)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_time(iso):
    if not iso:
        return None
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(timezone.utc)


def clock(dt):
    return dt.strftime("%I:%M %p").lstrip("0")


def describe_when(dt, precision):
    """Human text (UTC) for a launch date, honest about how precise it is."""
    if dt is None:
        return "Date TBD"
    p = precision or ""
    day = f"{dt.strftime('%b')} {dt.day}, {dt.year}"
    if p in EXACT:
        return f"{day}, {clock(dt)} UTC"
    if p in NEAR_EXACT:
        return f"{day}, around {dt.strftime('%I %p').lstrip('0')} UTC"
    if p == "Day":
        return day
    if p == "Month":
        return f"{MONTHS[dt.month - 1]} {dt.year}"
    m = re.match(r"Quarter (\d)", p)
    if m:
        return f"Q{m.group(1)} {dt.year}"
    m = re.match(r"Half (\d)", p)
    if m:
        return f"H{m.group(1)} {dt.year}"
    if p.startswith("Fiscal"):
        return f"Fiscal year {dt.year}"
    if p == "Year":
        return f"Sometime in {dt.year}"
    return day


STATUS_CLASS = {
    "go": "status-go", "success": "status-go",
    "tbd": "status-tbd", "tbc": "status-tbd",
    "hold": "status-hold", "failure": "status-hold", "partial failure": "status-hold",
    "in flight": "status-flight",
}


def simplify(launch):
    """Keep only the fields the site uses."""
    rocket = (launch.get("rocket") or {}).get("configuration") or {}
    mission = launch.get("mission") or {}
    pad = launch.get("pad") or {}
    status = launch.get("status") or {}
    precision = (launch.get("net_precision") or {}).get("name") or ""
    description = " ".join((mission.get("description") or "").split())
    if len(description) > MAX_DESCRIPTION:
        description = description[:MAX_DESCRIPTION].rsplit(" ", 1)[0] + "…"
    return {
        "id": launch.get("id"),
        "slug": launch.get("slug") or launch.get("id"),
        "name": launch.get("name") or "Unnamed launch",
        "net": launch.get("net"),
        "precision": precision,
        "status": status.get("name") or "Unknown",
        "status_abbrev": status.get("abbrev") or "",
        "rocket": rocket.get("full_name") or rocket.get("name") or "Unknown rocket",
        "provider": (launch.get("launch_service_provider") or {}).get("name") or "Unknown provider",
        "mission": mission.get("name") or "",
        "orbit": (mission.get("orbit") or {}).get("name") or "",
        "description": description,
        "pad": pad.get("name") or "Unknown pad",
        "location": (pad.get("location") or {}).get("name") or "",
        "webcast_live": bool(launch.get("webcast_live")),
    }


def card(l):
    dt = parse_time(l["net"])
    when = describe_when(dt, l["precision"])
    exact = l["precision"] in EXACT or l["precision"] in NEAR_EXACT
    status_class = STATUS_CLASS.get(l["status_abbrev"].lower(), "status-other")
    pad = l["pad"] + (f" • {l['location']}" if l["location"] else "")
    time_attrs = ""
    if dt is not None:
        time_attrs = f' datetime="{esc(l["net"])}" data-precision="{esc(l["precision"])}"'
    orbit = ""
    if l["orbit"] and l["orbit"] != "Unknown":
        orbit = f"""
          <div>
            <div class="label">Orbit</div>
            <div class="value">{esc(l["orbit"])}</div>
          </div>"""
    desc = f'\n        <p class="description">{esc(l["description"])}</p>' if l["description"] else ""
    return f"""      <article class="launch-card" id="{esc(l["slug"])}"{' data-exact="1"' if exact else ''}>
        <h3 class="launch-name">{esc(l["name"])}</h3>
        <div class="details">
          <div>
            <div class="label">Launch date (NET)</div>
            <div class="value"><time{time_attrs}>{esc(when)}</time></div>
          </div>
          <div>
            <div class="label">Rocket</div>
            <div class="value">{esc(l["rocket"])}</div>
          </div>
          <div>
            <div class="label">Provider</div>
            <div class="value">{esc(l["provider"])}</div>
          </div>
          <div>
            <div class="label">Status</div>
            <div class="value"><span class="status {status_class}">{esc(l["status"])}</span></div>
          </div>
          <div>
            <div class="label">Launch site</div>
            <div class="value">{esc(pad)}</div>
          </div>{orbit}
        </div>{desc}
      </article>"""


# Statuses that mean a launch is still ahead (everything else is a result)
PENDING = {"go", "tbd", "tbc", "hold"}


def is_finished(l, now):
    """True for launches that already happened (success, failure, deployed...)."""
    dt = parse_time(l["net"])
    if dt is None or dt > now:
        return False
    return l["status_abbrev"].lower() not in PENDING and l["status_abbrev"].lower() != "in flight"


def recent_html(recent):
    if not recent:
        return ""
    cards = "\n".join(card(l) for l in recent)
    return (f'  <section class="recent" aria-label="Recent launches">\n'
            f'    <h2 class="section-title">Recent launches</h2>\n'
            f'    <div class="launches">\n{cards}\n    </div>\n  </section>')


def countdown_html(launches, now):
    """Static fallback for the countdown box (JavaScript keeps it ticking)."""
    for l in launches:
        dt = parse_time(l["net"])
        if dt and dt > now and l["precision"] in EXACT | NEAR_EXACT:
            return (f'<div class="countdown-label">Next launch</div>\n'
                    f'    <div class="countdown-time" id="countdown-time">'
                    f'{esc(describe_when(dt, l["precision"]))}</div>\n'
                    f'    <div class="countdown-mission" id="countdown-mission">'
                    f'<a href="#{esc(l["slug"])}">{esc(l["name"])}</a></div>')
    return ('<div class="countdown-label">Next launch</div>\n'
            '    <div class="countdown-mission" id="countdown-mission">'
            'No launch time is confirmed yet. Check the list below.</div>')


def json_ld(launches):
    events = []
    for i, l in enumerate(launches, 1):
        if l["precision"] not in EXACT | NEAR_EXACT | {"Day"}:
            continue
        events.append({
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Event",
                "name": l["name"],
                "startDate": l["net"],
                "eventStatus": "https://schema.org/EventScheduled",
                "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                "description": l["description"] or f'{l["rocket"]} launch by {l["provider"]}',
                "location": {"@type": "Place", "name": l["location"] or l["pad"],
                             "address": l["location"] or l["pad"]},
                "organizer": {"@type": "Organization", "name": l["provider"]},
                "url": f'{SITE_URL}#{l["slug"]}',
            },
        })
    data = {"@context": "https://schema.org", "@type": "ItemList",
            "name": "Upcoming rocket launches", "itemListElement": events}
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def replace_block(page, name, content):
    pattern = re.compile(rf"(<!-- BUILD:{name} -->)(.*?)(<!-- /BUILD:{name} -->)", re.S)
    if not pattern.search(page):
        sys.exit(f"index.html is missing the BUILD:{name} markers")
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(3)}", page, count=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-file", help="use a saved API response instead of fetching")
    args = parser.parse_args()

    try:
        raw = json.loads(Path(args.from_file).read_text("utf-8")) if args.from_file else fetch(API_URL)
    except Exception as err:  # keep the last good page
        sys.exit(f"Could not get launch data, leaving the site unchanged: {err}")

    launches = [simplify(l) for l in raw.get("results", [])]
    if not launches:
        sys.exit("The API returned no launches, leaving the site unchanged.")

    now = datetime.now(timezone.utc)
    upcoming = [l for l in launches if not is_finished(l, now)]
    recent = [l for l in launches if is_finished(l, now)]
    recent.sort(key=lambda l: l["net"] or "", reverse=True)   # newest first
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    readable = f"{now.strftime('%b')} {now.day}, {now.year}, {clock(now)} UTC"

    page = INDEX.read_text("utf-8")
    page = replace_block(page, "LAUNCHES", "\n".join(card(l) for l in upcoming))
    page = replace_block(page, "RECENT", recent_html(recent))
    page = replace_block(page, "COUNTDOWN", "    " + countdown_html(upcoming, now))
    page = replace_block(page, "UPDATED",
                         f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                         f' • {len(upcoming)} upcoming launches')
    page = replace_block(page, "JSONLD", json_ld(upcoming))
    INDEX.write_text(page, "utf-8")

    DATA_FILE.write_text(json.dumps({"updated": stamp, "source": "The Space Devs Launch Library 2",
                                     "launches": launches}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    SITEMAP.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}</loc><lastmod>{stamp[:10]}</lastmod><changefreq>hourly</changefreq></url>\n'
        '</urlset>\n', "utf-8")
    print(f"Wrote {len(launches)} launches at {stamp}")


if __name__ == "__main__":
    main()
