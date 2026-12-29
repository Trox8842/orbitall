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
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---- Settings ---------------------------------------------------------------
SITE_URL = "https://orbitallspace.com/"   # change if you add a custom domain
API_URL = "https://ll.thespacedevs.com/2.3.0/launches/upcoming/?limit=25&mode=detailed"   # detailed includes webcast links
PREVIOUS_URL = "https://ll.thespacedevs.com/2.3.0/launches/previous/?limit=40&mode=detailed&net__gte={since}"
RECENT_DAYS = 14         # launches stay on the site this many days after liftoff
USER_AGENT = "OrbitAll/1.0 (+https://github.com/Trox8842/orbitall)"
MAX_DESCRIPTION = 260
MAX_STREAMS = 2          # watch links shown per launch
NEWS_URL = "https://api.spaceflightnewsapi.net/v4/articles/"
MAX_ARTICLES = 3        # articles shown per launch: researched ones first, then space news
ROUNDUP_SIZE = 4         # an article linked to this many launches or more is a roundup

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
DATA_FILE = ROOT / "launches.json"
FLAGS_DIR = ROOT / "images" / "flags"
BRIEFINGS_DIR = ROOT / "briefings"
NEWS_DIR = ROOT / "news"     # deep space news stories (see NEWS.md)
NEWS_DAYS = 30               # stories stay on the site this many days
NEWS_MAX = 12                # most stories shown at once
SITEMAP = ROOT / "sitemap.xml"
SPACEX_PAGE = ROOT / "spacex" / "index.html"   # made from index.html, SpaceX launches only
NEWS_PAGE = ROOT / "deep-space-news" / "index.html"
RECENT_PAGE = ROOT / "recent-launches" / "index.html"
GUIDES_FILE = ROOT / "rocket_guides.json"       # text for the rocket pages, one entry per rocket
HISTORY_FILE = ROOT / "rocket_history.json"     # past launches of those rockets; grows over time
HISTORY_SHOWN = 60           # past launches listed on a rocket page
BACKFILL_URL = "https://ll.thespacedevs.com/2.3.0/launches/previous/?limit=100&mode=detailed"
HOME_TEASER = 3              # stories and results previewed on the home page
NEWS_PAGE_DAYS = 90          # the Deep space news page keeps stories this long
NEWS_PAGE_MAX = 200
MORE_DAYS = 30               # "More articles" links stay on the site this long
MORE_MAX = 10                # "More articles" links shown per topic, newest first
ARTICLE_LOG = ROOT / "article_log.json"   # decisions on every collected article (see ARTICLES.md)
FUTURES_DIR = ROOT / "futures"      # Future of Space stories (see FUTURES.md)
FUTURES_FILE = ROOT / "futures_guides.json"     # the five categories and the explainer pages
FUTURES_PAGE = ROOT / "future-of-space" / "index.html"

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


def pick_streams(vids):
    """Choose up to MAX_STREAMS watch links: official English streams first."""
    streams = []
    for v in vids:
        url = (v.get("url") or "").strip()
        if not url.startswith("https://"):
            continue                      # only safe, secure links
        kind = ((v.get("type") or {}).get("name") or "")
        lang = ((v.get("language") or {}).get("code") or "")
        source = (v.get("source") or "").replace("www.", "")
        streams.append({
            "url": url,
            "publisher": (v.get("publisher") or "").strip(),
            "source": source,
            "official": kind.lower().startswith("official"),
            "language": ((v.get("language") or {}).get("name") or ""),
            "lang_code": lang,
            "start": v.get("start_time"),
            "priority": v.get("priority") if isinstance(v.get("priority"), int) else 99,
        })
    streams.sort(key=lambda s: (not s["official"], s["lang_code"] != "en", s["priority"]))
    seen, picked = set(), []
    for s in streams:
        if s["url"] in seen:
            continue
        seen.add(s["url"])
        picked.append(s)
    return picked[:MAX_STREAMS]


SITE_NAMES = {"youtube.com": "YouTube", "youtu.be": "YouTube", "x.com": "X", "twitter.com": "X",
              "twitch.tv": "Twitch", "facebook.com": "Facebook", "nasa.gov": "NASA+", "plus.nasa.gov": "NASA+"}


def stream_label(s, provider):
    site = SITE_NAMES.get(s["source"], s["source"] or "the web")
    who = s["publisher"]
    if who and who.lower() != site.lower():
        label = f"Watch on {site} · {who}"
    elif s["official"] and provider and provider != "Unknown provider":
        label = f"Watch {provider} on {site}"      # e.g. "Watch SpaceX on X"
    else:
        label = f"Watch on {site}"
    extras = []
    if not s["official"]:
        extras.append("fan re-stream")
    if s["lang_code"] and s["lang_code"] != "en" and s["language"]:
        extras.append(s["language"])
    return label + (f" ({', '.join(extras)})" if extras else "")


STREAM_LEAD_HOURS = 8     # coverage never starts earlier than this before liftoff


def watch_html(l, finished):
    if not l["streams"] or finished:
        return ""
    links = []
    for s in l["streams"]:
        cls = "watch-link" + ("" if s["official"] else " watch-alt")
        # Brand colors: YouTube red for YouTube links, SpaceX black for SpaceX's own stream
        if SITE_NAMES.get(s["source"]) == "YouTube":
            cls += " watch-youtube"
        elif s["official"] and "spacex" in (l["provider"] + " " + s["publisher"]).lower():
            cls += " watch-spacex"
        links.append(f'          <a class="{cls}" href="{esc(s["url"])}" target="_blank" '
                     f'rel="noopener nofollow">▶ {esc(stream_label(s, l["provider"]))}</a>')
    # When a launch slips, its streams can keep the old start time for days. Ignore those,
    # or the page would say "LIVE NOW" long before the launch.
    net = parse_time(l["net"])
    starts = sorted(s["start"] for s in l["streams"]
                    if s["start"] and net and parse_time(s["start"]) >= net - timedelta(hours=STREAM_LEAD_HOURS))
    start_attr = f' data-stream-start="{esc(starts[0])}"' if starts else ""
    note = ""
    if starts:
        st = parse_time(starts[0])
        note = (f'\n          <span class="stream-note">Stream starts <time datetime="{esc(starts[0])}" '
                f'data-precision="Minute">{esc(describe_when(st, "Minute"))}</time></span>')
    live = ' data-live="1"' if l["webcast_live"] else ""
    return (f'\n        <div class="watch"{start_attr} data-net="{esc(l["net"])}"{live}>\n'
            f'          <span class="live-badge">● LIVE NOW</span>\n'
            + "\n".join(links) + note + "\n        </div>")


def article_key(url):
    from collect_articles import key
    return key(url)


def load_log():
    """Decisions made by the news runs. A broken log never stops the launch list."""
    try:
        return json.loads(ARTICLE_LOG.read_text("utf-8")) if ARTICLE_LOG.exists() else []
    except Exception as err:
        print(f"Skipping unreadable article log: {err}")
        return []


def opinion_filter(log):
    """True for articles that must never be linked: marked or labelled as opinion."""
    blocked = {article_key(e.get("url")) for e in log if e.get("reason") == "opinion"}
    rules = json.loads((ROOT / "article_sources.json").read_text("utf-8"))["opinion"]

    def is_opinion(title, url):
        return (article_key(url) in blocked or any(re.search(x, title, re.I) for x in rules["title"])
                or any(re.search(x, url, re.I) for x in rules["url"]))
    return is_opinion


def more_articles(log, now, used):
    """topic -> articles with the decision "link", newest first, leaving out any already in a story."""
    out = {}
    for e in log:
        dt = parse_time(e.get("published") or "")
        if (e.get("decision") != "link" or not dt or dt < now - timedelta(days=MORE_DAYS)
                or not (e.get("url") or "").startswith("https://") or article_key(e["url"]) in used):
            continue
        out.setdefault(e.get("topic"), []).append({**e, "dt": dt})
    for items in out.values():
        items.sort(key=lambda e: e["dt"], reverse=True)
        del items[MORE_MAX:]
    return out


def more_html(more, topics, label=True):
    """Fold-out lists of further articles: headline, publisher and date only."""
    parts = []
    for t in topics:
        items = more.get(t) or []
        if not items:
            continue
        rows = "\n".join(
            f'        <li><a href="{esc(e["url"])}" target="_blank" rel="noopener">{esc(e["title"])}</a> '
            f'<span class="related-meta">{esc(e["site"])} · {e["dt"].strftime("%b")} {e["dt"].day}, {e["dt"].year}</span></li>'
            for e in items)
        name = f"More {t} articles" if label else "More articles"
        count = f'{len(items)} article{"" if len(items) == 1 else "s"}'
        parts.append(f'    <details class="related">\n      <summary><span class="briefing-label">{esc(name)}</span> '
                     f'<span class="related-count">{count}</span></summary>\n'
                     f'      <ul class="related-list">\n{rows}\n      </ul>\n    </details>\n')
    return "".join(parts)


def fetch_news(launch_ids):
    """One request (plus a few pages if needed) for articles about all launches."""
    from urllib.parse import urlencode
    url = NEWS_URL + "?" + urlencode({"launch": ",".join(launch_ids), "limit": 100,
                                       "ordering": "-published_at"})
    articles = []
    for _ in range(3):                       # at most 300 articles
        page = fetch(url)
        articles += page.get("results", [])
        url = page.get("next")
        if not url:
            break
    return articles


def group_news(articles, launch_ids, is_opinion=lambda title, url: False):
    """Map launch ID -> up to MAX_ARTICLES articles, newest first.

    Articles about this launch alone come first; roundups (weekly previews and
    articles tagged to many launches) only fill the slots that are left."""
    wanted = set(launch_ids)
    by_launch = {i: [] for i in launch_ids}
    for a in articles:
        url = (a.get("url") or "").strip()
        if not url.startswith("https://") or not a.get("title"):
            continue                          # only safe, secure links
        if is_opinion(a["title"], url):
            continue                          # OrbitAll links reporting, not opinion
        linked = [x.get("launch_id") for x in a.get("launches") or []]
        item = {
            "title": " ".join(a["title"].split()),
            "url": url,
            "site": a.get("news_site") or "",
            "published": a.get("published_at") or "",
            "roundup": len(linked) >= ROUNDUP_SIZE,
        }
        for lid in linked:
            if lid in wanted and all(x["url"] != url for x in by_launch[lid]):
                by_launch[lid].append(item)
    for lid, items in by_launch.items():
        items.sort(key=lambda x: x["published"], reverse=True)
        specific = [x for x in items if not x["roundup"]]
        roundups = [x for x in items if x["roundup"]]
        picked = (specific + roundups)[:MAX_ARTICLES]
        picked.sort(key=lambda x: x["published"], reverse=True)
        by_launch[lid] = picked
    return by_launch


def previous_news():
    """News from the last good build, used if the news service is down."""
    try:
        old = json.loads(DATA_FILE.read_text("utf-8"))
        return {l["id"]: l.get("news", []) for l in old.get("launches", [])}
    except Exception:
        return {}


def load_briefings():
    """Research saved by the daily briefing task: briefings/<launch id>.json,
    plus shared notes in briefings/shared/*.json for repeat missions."""
    own, shared = {}, []
    if BRIEFINGS_DIR.exists():
        for f in BRIEFINGS_DIR.glob("*.json"):
            try:
                b = json.loads(f.read_text("utf-8"))
                if b.get("launch_id"):
                    own[b["launch_id"]] = b
            except Exception as err:
                print(f"Skipping unreadable briefing {f.name}: {err}")
        for f in (BRIEFINGS_DIR / "shared").glob("*.json"):
            try:
                shared.append(json.loads(f.read_text("utf-8")))
            except Exception as err:
                print(f"Skipping unreadable shared note {f.name}: {err}")
    return own, shared


def apply_briefing(l, own, shared):
    b = own.get(l["id"]) or {}
    why = (b.get("why_it_matters") or "").strip()
    if not why:
        for s in shared:
            names = [x.lower() for x in s.get("name_contains", [])]
            rockets = [x.lower() for x in s.get("rocket_contains", [])]
            if (any(x in l["name"].lower() for x in names)
                    and (not rockets or any(x in l["rocket"].lower() for x in rockets))):
                why = (s.get("why_it_matters") or "").strip()
                break
    l["why"] = why
    if b.get("classified"):
        l["classified"] = True
    picked = []
    for a in b.get("articles") or []:
        url = (a.get("url") or "").strip()
        if url.startswith("https://") and a.get("title"):
            picked.append({"title": " ".join(a["title"].split()), "url": url,
                           "site": a.get("site") or "", "published": a.get("published") or "",
                           "impact": a.get("angle") == "impact"})
    l["briefing_articles"] = picked
    l["landing"] = [x for x in b.get("landing") or [] if isinstance(x, dict) and x.get("part")]


def landing_sentences(l):
    """Planned or finished landings of a launch, from "landing" in its briefing (see BRIEFINGS.md).
    Plans are stored as minutes after liftoff, so they move when the launch does, and are only
    shown once the liftoff time itself is known."""
    out = []
    net = parse_time(l.get("net"))
    for x in l.get("landing") or []:
        part, result = esc(x["part"]), (x.get("result") or "").strip()
        dt = parse_time(x.get("time"))
        if result:
            when = (f': <time datetime="{esc(x["time"])}" data-precision="Minute">{esc(describe_when(dt, "Minute"))}</time>'
                    if dt else "")
            out.append(f'<strong>{part}</strong> {esc(result)}{when}')
        elif net and x.get("minutes_after_liftoff") is not None and l.get("precision") in EXACT:
            dt = net + timedelta(minutes=x["minutes_after_liftoff"])
            iso = dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            out.append(f'<strong>{part}</strong> {esc(x.get("plan") or "planned landing")}: '
                       f'<time datetime="{iso}" data-precision="Minute">{esc(describe_when(dt, "Minute"))}</time> (planned)')
    return out


def landing_html(l, indent="        "):
    rows = "".join(f"<li>{x}</li>" for x in landing_sentences(l))
    return f'\n{indent}<ul class="landing" aria-label="Landing">{rows}</ul>' if rows else ""


def news_html(l):
    """Mission briefing: Why it matters, researched articles first, then space news."""
    items, seen = [], set()
    news = l.get("news") or []
    # Weekly roundups (articles tagged to many launches) only fill out a list that already
    # has articles about this launch; on their own they look unrelated, so they're hidden.
    if not l.get("briefing_articles") and all(a.get("roundup") for a in news):
        news = []
    for a in (l.get("briefing_articles") or []) + news:
        if a["url"] not in seen:
            seen.add(a["url"])
            items.append(a)
    items = items[:MAX_ARTICLES]
    why = l.get("why") or ""
    if not items and not why:
        return ""
    rows = []
    for a in items:
        dt = parse_time(a["published"])
        date = f"{dt.strftime('%b')} {dt.day}, {dt.year}" if dt else ""
        meta = " · ".join(x for x in (a["site"], date) if x)
        tag = '<span class="impact-tag">Impact</span> ' if a.get("impact") else ""
        rows.append(f'            <li>{tag}<a href="{esc(a["url"])}" target="_blank" rel="noopener">'
                    f'{esc(a["title"])}</a> <span class="related-meta">{esc(meta)}</span></li>')
    parts = []
    if why:
        parts.append("Why it matters")
    if items:
        parts.append(f'{len(items)} {"article" if len(items) == 1 else "articles"}')
    why_html = (f'          <p class="why"><span class="why-label">Why it matters</span> {esc(why)}</p>\n'
                if why else "")
    list_html = ('          <ul class="related-list">\n' + "\n".join(rows) + "\n          </ul>\n"
                 if rows else "")
    credit = ('Space news linked by the <a href="https://spaceflightnewsapi.net/" target="_blank" '
              'rel="noopener">Spaceflight News API</a>.')
    if why or l.get("briefing_articles"):
        credit += " Why it matters and Impact articles are researched by OrbitAll with AI help; check the sources."
    return (f'\n        <details class="related">\n'
            f'          <summary><span class="briefing-label">Mission briefing</span> '
            f'<span class="related-count">{" · ".join(parts)}</span></summary>\n'
            + why_html + list_html +
            f'          <p class="related-credit">{credit}</p>\n'
            f'        </details>')


def load_news(now, days=NEWS_DAYS, limit=NEWS_MAX, folder=NEWS_DIR):
    """Stories saved by the news tasks: news/*.json (or futures/*.json), newest first.
    Only stories from the last `days` days with at least one secure link are shown."""
    stories = []
    if not folder.exists():
        return stories
    since = now - timedelta(days=days)
    for f in folder.glob("*.json"):
        try:
            s = json.loads(f.read_text("utf-8"))
        except Exception as err:
            print(f"Skipping unreadable news story {f.name}: {err}")
            continue
        dt = parse_time(s.get("date") or "")
        arts = [a for a in s.get("articles") or []
                if (a.get("url") or "").startswith("https://") and a.get("title")]
        summary = (s.get("summary") or "").strip()
        if not dt or dt < since or dt > now + timedelta(days=1) or not arts or not summary:
            continue
        stories.append({"slug": f.stem[11:], "file": f.stem, "kind": "futures" if folder == FUTURES_DIR else "news",
                        "headline": " ".join((s.get("headline") or "").split()), "date": dt, "topic": s.get("topic") or s.get("category") or "", "summary": summary,
                        "mission": s.get("mission") or s.get("project") or "", "articles": arts,
                        "why": (s.get("why") or "").strip(), "big_picture": (s.get("big_picture") or "").strip(),
                        "added": parse_time(s.get("added") or "") or dt,
                        "photo": s.get("photo") if isinstance(s.get("photo"), dict) else None})
    stories.sort(key=lambda s: s["date"], reverse=True)
    return stories[:limit]


def story_card(s, tags=None):
    lead, others = s["articles"][0], s["articles"][1:]
    date = f"{s['date'].strftime('%b')} {s['date'].day}, {s['date'].year}"
    tags = "".join(f'<span class="news-tag">{esc(t)}</span>' for t in (tags or (s["topic"], s["mission"])) if t)
    big = s.get("big_picture") or s.get("why")     # news stories use big_picture, Future of Space stories use why
    why = f'\n        <p class="news-why"><strong>THE BIG PICTURE:</strong> {esc(big)}</p>' if big else ""
    path = story_path(s)
    if path:   # the headline opens OrbitAll's own page; the sources are listed under it
        links = ", ".join(f'<a href="{esc(a["url"])}" target="_blank" rel="noopener">{esc(a.get("site") or "Source")}</a>'
                          for a in s["articles"])
        photo = photo_file(s)
        thumb = (f'        <a class="news-photo" href="{path}" tabindex="-1" aria-hidden="true">'
                 f'<img src="{path}photo.jpg" alt="" loading="lazy" decoding="async"></a>\n') if photo else ""
        return (f'      <article class="news-card{" has-photo" if photo else ""}" id="{esc(s["slug"])}">\n'
                f'{thumb}'
                f'        <div class="news-tags">{tags}</div>\n'
                f'        <h3 class="news-title"><a href="{path}">{esc(headline(s))}</a></h3>\n'
                f'        <p class="news-meta">{esc(date)}</p>\n'
                f'        <p class="news-summary">{esc(s["summary"])}</p>{why}\n'
                f'        <p class="news-more">Sources: {links}</p>\n'
                f'      </article>')
    meta = " · ".join(x for x in (lead.get("site"), date) if x)
    more_html = ""
    if others:
        links = ", ".join(f'<a href="{esc(a["url"])}" target="_blank" rel="noopener">'
                          f'{esc(a.get("site") or "More")}</a>' for a in others)
        more_html = f'\n        <p class="news-more">Also: {links}</p>'
    return (f'      <article class="news-card" id="{esc(s["slug"])}">\n'
            f'        <div class="news-tags">{tags}</div>\n'
            f'        <h3 class="news-title"><a href="{esc(lead["url"])}" target="_blank" rel="noopener">'
            f'{esc(" ".join(lead["title"].split()))}</a></h3>\n'
            f'        <p class="news-meta">{esc(meta)}</p>\n'
            f'        <p class="news-summary">{esc(s["summary"])}</p>{why}{more_html}\n'
            f'      </article>')


# ---- Story pages: <section>/<file name>/ ------------------------------------
try:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import story_image                 # needs Pillow; without it pages use the site's own preview image
except ImportError:
    story_image = None

# Each story has its own page for STORY_DAYS days. After that the build deletes the page, and 404.html
# sends anyone who follows an old link to the story's section page. So the site never grows without end.
# ---- Live spacewalks ----------------------------------------------------------
# A bar on the home page and on the matching story page, from a day before a spacewalk until it
# ends, with a link to the official stream. The script in the bar keeps it right between builds.
EVENTS_URL = "https://ll.thespacedevs.com/2.3.0/events/upcoming/?limit=20&mode=detailed"
EVENT_TYPES = {"EVA"}        # Launch Library's name for a spacewalk
EVENT_LEAD_HOURS = 24        # the bar appears this long before the start
EVENT_MAX_HOURS = 9          # the longest a bar stays up when no end time is listed
EVENT_STORY_DAYS = 10        # a story this recent about spacewalks on the same station gets the bar


def simplify_event(e):
    """The parts of a Launch Library event the site needs, or None if it isn't a timed spacewalk with a stream."""
    start = parse_time(e.get("date"))
    if ((e.get("type") or {}).get("name") not in EVENT_TYPES or not start
            or (e.get("date_precision") or {}).get("name") not in EXACT):
        return None
    vids = e.get("vid_urls") or []
    streams = [s for s in pick_streams(vids) if s["official"]]
    if not streams:
        return None
    streams.sort(key=lambda s: SITE_NAMES.get(s["source"]) != "NASA+")     # NASA's own service first
    early, late = start - timedelta(hours=STREAM_LEAD_HOURS), start + timedelta(hours=EVENT_MAX_HOURS)
    # Ignore stream times that belong to an earlier date (they can stay behind when a spacewalk slips)
    opens = [t for t in (parse_time(v.get("start_time")) for v in vids) if t and early <= t <= start]
    ends = [t for t in (parse_time(v.get("end_time")) for v in vids) if t and start < t <= late]
    loc = e.get("location")
    iso = "%Y-%m-%dT%H:%M:%SZ"
    return {"id": e.get("id"), "name": e.get("name") or "", "place": (loc.get("name") if isinstance(loc, dict) else loc) or "",
            "start": start.strftime(iso), "opens": min(opens, default=start).strftime(iso),
            "ends": max(ends, default=late).strftime(iso), "webcast_live": bool(e.get("webcast_live")), "streams": streams}


def current_event(events, now):
    """The spacewalk to show now: under way, or starting before the next few builds need it."""
    for e in sorted(events, key=lambda e: e["start"]):
        start = parse_time(e["start"])
        # An hour after the planned start, trust the feed: no live webcast means it is over
        over = now > parse_time(e["ends"]) or (now > start + timedelta(hours=1) and not e["webcast_live"])
        if not over and start - timedelta(hours=EVENT_LEAD_HOURS + 3) <= now:
            return e
    return None


def event_story(e, stories, now):
    """The newest recent story about spacewalks at the same station, or None."""
    if not e or not e["place"]:
        return None
    found = [s for s in stories if s["topic"] == "Human spaceflight" and s["mission"] == e["place"] and story_path(s)
             and s["date"] >= now - timedelta(days=EVENT_STORY_DAYS)
             and re.search(r"spacewalk", headline(s) + " " + s["summary"], re.I)]
    return max(found, key=lambda s: s["date"], default=None)


EVENT_SCRIPT = """  <script>
    // Shows the spacewalk bar only from a day before until it ends, with times in the reader's time zone
    (function () {
      const bar = document.querySelector(".event-bar"), d = bar.dataset, at = k => new Date(d[k]).getTime();
      const time = bar.querySelector("time"), start = new Date(d.start);
      const clock = start.toLocaleTimeString([], { hour: "numeric", minute: "2-digit", timeZoneName: "short" });
      function update() {
        const now = Date.now(), today = new Date(), next = new Date();
        next.setDate(next.getDate() + 1);
        const live = now >= at("opens") && now <= at("ends");
        bar.hidden = now > at("ends") || now < at("start") - LEAD * 3600000;
        bar.classList.toggle("is-live", live);
        const day = start.toDateString() === today.toDateString() ? "today"
          : start.toDateString() === next.toDateString() ? "tomorrow"
          : start.toLocaleDateString([], { weekday: "long" });
        time.textContent = "Planned start: " + day + ", " + clock;
      }
      update();
      setInterval(update, 30000);
    })();
  </script>""".replace("LEAD", str(EVENT_LEAD_HOURS))


def event_html(e, now, link="", limit=1):
    """The bar. link: the story to read (home page). limit: how many streams to offer."""
    if not e:
        return ""
    start = parse_time(e["start"])
    place = "the space station" if e["place"] == "International Space Station" else e["place"] or "the station"
    title = f"Spacewalk outside {esc(place)}"
    if link:
        title = f'<a href="{esc(link)}">{title}</a>'
    links = []
    for s in e["streams"][:limit]:
        site = SITE_NAMES.get(s["source"], s["source"] or "the web")
        who = f' · {s["publisher"]}' if s["publisher"] and not site.startswith(s["publisher"]) else ""
        cls = "watch-link" + (" watch-youtube" if site == "YouTube" else "")
        links.append(f'    <a class="{cls}" href="{esc(s["url"])}" target="_blank" rel="noopener nofollow">▶ Watch on {esc(site + who)}</a>')
    hidden = "" if start - timedelta(hours=EVENT_LEAD_HOURS) <= now else " hidden"
    return (f'  <aside class="event-bar" aria-label="Spacewalk" data-start="{e["start"]}" data-opens="{e["opens"]}" data-ends="{e["ends"]}"{hidden}>\n'
            f'    <span class="live-badge">● LIVE NOW</span>\n'
            f'    <span class="event-title">🧑‍🚀 {title}</span>\n'
            f'    <time datetime="{e["start"]}">Planned start: {esc(describe_when(start, "Minute"))}</time>\n'
            + "\n".join(links) + "\n  </aside>\n" + EVENT_SCRIPT)


def previous_events():
    """The events saved by the last build, for when the feed can't be reached."""
    try:
        return json.loads(DATA_FILE.read_text("utf-8")).get("events", [])
    except Exception:
        return []


STORY_DAYS = 90
STORY_CUTOFF = None          # set in main(): stories older than this have no page
STORY_FOLDER = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")
STORY_CSS = """
    .story-brand { text-align: center; margin: 0 0 1.2rem; }
    .story-brand .logo { max-width: 110px; }
    .story-page { max-width: 760px; margin: 1.4rem auto 2rem; }
    .story-page .news-card { padding: 1.5rem 1.6rem; gap: 0.7rem; }
    .story-page h1 { font-family: 'Space Grotesk', sans-serif; font-size: 1.85rem; font-weight: 600; line-height: 1.25; margin: 0.2rem 0 0; }
    .story-page .news-summary { font-size: 1.12rem; }
    .story-page h2 { font-family: 'Space Grotesk', sans-serif; font-size: 1.15rem; margin: 1rem 0 0.2rem; }
    .story-page .news-meta a { color: var(--accent); }
    .story-photo { margin: 0.3rem 0 0.2rem; }
    .story-photo img { display: block; width: 100%; height: auto; border-radius: 12px; }
    .story-photo figcaption { color: var(--muted); font-size: 0.85rem; margin-top: 0.45rem; }
    .story-photo figcaption a { color: var(--muted); }
    .story-sources { margin: 0; padding-left: 1.2rem; }
    .story-sources li { margin: 0.5rem 0; }
    .story-sources a { color: var(--accent); }
    .story-sources span { color: var(--muted); font-size: 0.92rem; }
    .story-related { margin: 0; padding-left: 1.2rem; }
    .story-related li { margin: 0.45rem 0; }
    .story-related a { color: var(--text); }
    .story-related a:hover, .story-related a:focus-visible { color: var(--accent); }
    @media (max-width: 600px) { .story-page h1 { font-size: 1.5rem; } .story-page .news-card { padding: 1.15rem 1.1rem; } }
"""


STORY_MORE = {"deep-space-news": "deep space news", "human-spaceflight": "human spaceflight news",
              "spacex": "SpaceX news", "future-of-space": "Future of Space stories"}


def story_section(s):
    if s.get("kind") == "futures":
        return "future-of-space", "Future of Space"
    if s["topic"] == "Human spaceflight":
        return "human-spaceflight", "Human spaceflight"
    if s["topic"] == "SpaceX":
        return "spacex", "SpaceX"
    return "deep-space-news", "Deep space news"


def story_path(s):
    """The story's own page, from the top of the site, or "" if it has none (too old)."""
    if STORY_CUTOFF is None or not s.get("file") or s["date"] < STORY_CUTOFF:
        return ""
    return f"/{story_section(s)[0]}/{s['file']}/"


def headline(s):
    return s.get("headline") or " ".join(s["articles"][0]["title"].split())


def photo_file(s):
    """The story's downloaded photo (story folder/photo.jpg), or None. See PHOTOS.md."""
    if not s.get("photo") or not story_path(s):
        return None
    f = ROOT / story_path(s).strip("/") / "photo.jpg"
    return f if f.exists() else None


def fetch_photos(stories):
    """Download each story's photo once (the GitHub Action has the internet access and Pillow for it).
    A photo is fetched again only if its address in the story file changes. Failures never stop the build."""
    if not story_image:
        return
    for s in stories:
        url = (s.get("photo") or {}).get("url") or ""
        if not story_path(s) or not url.startswith(("https://", "file://")):
            continue
        f = ROOT / story_path(s).strip("/") / "photo.jpg"
        if f.exists() and story_image.photo_source(f) == url:
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read(25_000_000)
            f.parent.mkdir(parents=True, exist_ok=True)
            story_image.save_photo(data, f, url)
            print(f"Photo saved for {s['file']}")
        except Exception as err:
            print(f"Photo for {s['file']} not saved: {err}")


def photo_caption(s):
    ph = s["photo"]
    credit = esc(ph.get("credit") or "")
    if (ph.get("page") or "").startswith("https://"):
        credit = f'<a href="{esc(ph["page"])}" target="_blank" rel="noopener">{credit}</a>'
    lic = ph.get("license") or ""
    lic = f" ({esc(lic)})" if lic and not lic.lower().startswith("public domain") else ""
    return f'{esc(ph.get("caption") or "")} Credit: {credit}{lic}'.strip()


def short_text(text, limit=158):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def story_page(home, s, related, image=None, event=""):
    """A lean page for one story, using the home page's styles, counters, sign-up box and footer."""
    def part(pattern):
        m = re.search(pattern, home, re.S)
        if not m:
            sys.exit(f"story page: could not find {pattern} in index.html")
        return m.group(0)
    style = part(r"<style>.*?</style>").replace("</style>", STORY_CSS + "  </style>")
    fonts = part(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">.*?rel="stylesheet">')
    counters = part(r"<!-- Google Analytics -->.*?<!-- End Cloudflare Web Analytics -->")
    footer = part(r"<footer>.*?</footer>")
    signup = part(r'  <section class="newsletter" aria-label="Newsletter signup">.*?</section>')
    sky = part(r'<canvas id="sky" aria-hidden="true"></canvas>')
    sky_script = part(r'<script>\s*// ---- Night sky background.*?</script>')
    folder, section = story_section(s)
    url = SITE_URL + story_path(s).lstrip("/")
    image = image or SITE_URL + "images/og-image.png"
    photo = photo_file(s)
    figure, images = "", [image]
    if photo:
        pw, phh = story_image.photo_size(photo)
        figure = (f'      <figure class="story-photo">\n        <img src="photo.jpg" alt="{esc(s["photo"].get("alt") or "")}" '
                  f'width="{pw}" height="{phh}" fetchpriority="high">\n'
                  f'        <figcaption>{photo_caption(s)}</figcaption>\n      </figure>\n')
        images = [url + "photo.jpg", image]
    image_alt = esc(headline(s)) if image.endswith("preview.jpg") else "OrbitAll logo: a blue planet with orbit rings"
    title = esc(headline(s))
    desc = esc(short_text(s["summary"]))
    date = f"{s['date'].strftime('%B')} {s['date'].day}, {s['date'].year}"
    added = max(s.get("added") or s["date"], s["date"])
    published_iso = added.strftime("%Y-%m-%dT%H:%M:%SZ")
    published = f"{added.strftime('%b')} {added.day}, {added.year}"
    news_from = "" if added.date() == s["date"].date() else f" · News from {s['date'].strftime('%b')} {s['date'].day}, {s['date'].year}"
    big = s.get("big_picture") or s.get("why")
    tags = "".join(f'<span class="news-tag">{esc(t)}</span>' for t in (s["topic"], s["mission"]) if t)
    sources = "\n".join(
        f'          <li><a href="{esc(a["url"])}" target="_blank" rel="noopener">{esc(" ".join(a["title"].split()))}</a> '
        f'<span>{esc(a.get("site") or "")}</span></li>' for a in s["articles"])
    more = "\n".join(f'          <li><a href="{story_path(r)}">{esc(headline(r))}</a></li>' for r in related)
    more = (f'        <h2>More {esc(STORY_MORE[folder])}</h2>\n'
            f'        <ul class="story-related">\n{more}\n        </ul>\n') if related else ""
    nav = "\n".join(f'    <a href="{h}"{" aria-current=\"page\"" if h == f"/{folder}/" else ""}>{n}</a>'
                     for h, n in [("/", "All launches"), ("/spacex/", "SpaceX"), ("/human-spaceflight/", "Human spaceflight"),
                                  ("/deep-space-news/", "Deep space news"), ("/future-of-space/", "Future of Space"),
                                  ("/recent-launches/", "Recent launches")])
    data = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": headline(s)[:110],
            "description": short_text(s["summary"]), "datePublished": published_iso, "dateModified": published_iso, "isAccessibleForFree": True,
            "mainEntityOfPage": url, "image": images,
            "author": {"@type": "Organization", "name": "OrbitAll", "url": SITE_URL + "about/"},
            "publisher": {"@type": "NewsMediaOrganization", "name": "OrbitAll", "url": SITE_URL,
                          "logo": {"@type": "ImageObject", "url": SITE_URL + "images/orbitall-logo.png"}},
            "isBasedOn": [a["url"] for a in s["articles"]]}
    jsonld = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} | OrbitAll</title>
  <meta name="description" content="{desc}">
  <link rel="canonical" href="{url}">
  <meta name="robots" content="index, follow">
  <meta name="theme-color" content="#05070f">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="OrbitAll">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{image_alt}">
  <meta property="article:published_time" content="{published_iso}">
  <link rel="alternate" type="application/rss+xml" title="OrbitAll: all stories" href="/feed.xml">
  <link rel="alternate" type="application/rss+xml" title="OrbitAll: {esc(section)}" href="/{folder}/feed.xml">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{image}">
  <link rel="icon" type="image/png" sizes="32x32" href="/images/favicon-32.png">
  <link rel="icon" type="image/png" sizes="48x48" href="/images/favicon-48.png">
  <link rel="apple-touch-icon" href="/images/apple-touch-icon.png">
<script type="application/ld+json">
{jsonld}
</script>
  {fonts}
  {style}
</head>
<body>
  {sky}
  <p class="story-brand"><a href="/"><picture><source srcset="/images/orbitall-logo.webp" type="image/webp">
    <img src="/images/orbitall-logo.png" alt="OrbitAll home" class="logo" width="560" height="688"></picture></a></p>
  <nav class="jump-nav" aria-label="Pages">
{nav}
  </nav>
  <main class="story-page">
{event}    <article class="news-card">
      <div class="news-tags">{tags}</div>
      <h1>{title}</h1>
      <p class="news-meta">By <a href="/about/">OrbitAll</a> · <time datetime="{published_iso}">Published {published}</time>{news_from} · <a href="/{folder}/">{esc(section)}</a></p>
{figure}      <p class="news-summary">{esc(s["summary"])}</p>
{f'      <p class="news-why"><strong>THE BIG PICTURE:</strong> {esc(big)}</p>' if big else ""}
      <h2>Read the reporting</h2>
      <ol class="story-sources">
{sources}
      </ol>
{more}      <p class="see-all"><a href="/{folder}/">See all {esc(section if section == "SpaceX" else section.lower())} stories →</a></p>
      <p class="related-credit">Picked and summarized by OrbitAll with AI help from the reports above.</p>
    </article>
  </main>
{signup}
  {footer}
  <script>
    function handleNewsletter(n = "") {{
      const msg = document.getElementById("newsletter-msg" + n);
      msg.style.display = "block";
      msg.style.color = "var(--success)";
      msg.textContent = "Almost done! Check your inbox and spam folder, then click the confirmation link to finish signing up.";
      setTimeout(() => {{ document.getElementById("email" + n).value = ""; }}, 500);
    }}
  </script>
  {sky_script}
  {counters}
</body>
</html>
"""


FEED_MAX = 50              # newest stories in each RSS feed
FEEDS = {"": ("OrbitAll: space news", "Every new OrbitAll story: SpaceX, astronauts, deep space and the future of space."),
         "deep-space-news": ("OrbitAll: Deep space news", "New discoveries from the Moon, Mars, the planets, the Sun and the big telescopes."),
         "human-spaceflight": ("OrbitAll: Human spaceflight", "Astronauts, spacewalks, space stations and crew ships."),
         "spacex": ("OrbitAll: SpaceX", "SpaceX news: Starship, the Moon lander, Starlink and more."),
         "future-of-space": ("OrbitAll: Future of Space", "Space projects that could change life on Earth.")}


def rfc822(dt):
    return dt.strftime("%a, %d %b %Y %H:%M:%S +0000")


def feed_xml(folder, stories):
    """An RSS 2.0 feed of the newest stories (all sections, or one), linking to their OrbitAll pages."""
    title, desc = FEEDS[folder]
    home_url = SITE_URL + (folder + "/" if folder else "")
    self_url = home_url + "feed.xml"
    items = []
    for s in stories[:FEED_MAX]:
        url = SITE_URL + story_path(s).lstrip("/")
        big = s.get("big_picture") or s.get("why")
        body = f"<p>{esc(s['summary'])}</p>" + (f"<p><strong>The Big Picture:</strong> {esc(big)}</p>" if big else "")
        body += "<p>Sources: " + ", ".join(f'<a href="{esc(a["url"])}">{esc(a.get("site") or "Source")}</a>' for a in s["articles"]) + "</p>"
        image = ROOT / story_path(s).strip("/") / "preview.jpg"
        enclosure = (f'\n      <enclosure url="{url}preview.jpg" length="{image.stat().st_size}" type="image/jpeg"/>'
                     if image.exists() else "")
        added = max(s.get("added") or s["date"], s["date"])
        items.append(f"""    <item>
      <title>{esc(headline(s))}</title>
      <link>{url}</link>
      <guid isPermaLink="true">{url}</guid>
      <pubDate>{rfc822(added)}</pubDate>
      <category>{esc(s["topic"])}</category>
      <description>{esc(body)}</description>{enclosure}
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(title)}</title>
    <link>{home_url}</link>
    <description>{esc(desc)}</description>
    <language>en</language>
    <atom:link href="{self_url}" rel="self" type="application/rss+xml"/>
    <image><url>{SITE_URL}images/apple-touch-icon.png</url><title>{esc(title)}</title><link>{home_url}</link></image>
{chr(10).join(items)}
  </channel>
</rss>
"""


def news_sitemap(stories, now):
    """Google News sitemap: story pages OrbitAll published in the last 2 days (Google's rule)."""
    rows = []
    for s in stories:
        added = max(s.get("added") or s["date"], s["date"])
        if story_path(s) and added >= now - timedelta(days=2):
            rows.append(f"""  <url>
    <loc>{SITE_URL}{story_path(s).lstrip("/")}</loc>
    <news:news>
      <news:publication><news:name>OrbitAll</news:name><news:language>en</news:language></news:publication>
      <news:publication_date>{added.strftime("%Y-%m-%dT%H:%M:%SZ")}</news:publication_date>
      <news:title>{esc(headline(s))}</news:title>
    </news:news>
  </url>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n' + "\n".join(rows) + ("\n" if rows else "")
            + "</urlset>\n")


def write_if_changed(path, text):
    if not path.exists() or path.read_text("utf-8") != text:
        path.write_text(text, "utf-8")


def write_story_pages(home, stories, event_for=None, event=""):
    """Write a page for every story younger than STORY_DAYS and delete older story pages. Returns their paths."""
    by_section = {}
    for s in stories:
        if story_path(s):
            by_section.setdefault(story_section(s)[0], []).append(s)
    written = []
    for folder, group in by_section.items():
        group.sort(key=lambda s: s["date"], reverse=True)
        for i, s in enumerate(group):
            # The 4 stories just before this one (newer ones for the oldest pages), so a new story
            # doesn't rewrite every older page: fewer changed files in the repo each run.
            related = (group[i + 1:] + group[:i][::-1])[:4]
            path = ROOT / story_path(s).strip("/") / "index.html"
            path.parent.mkdir(parents=True, exist_ok=True)
            image = None
            if story_image:
                tag = s["topic"] if not s["mission"] or len(s["topic"] + s["mission"]) > 34 else f'{s["topic"]} · {s["mission"]}'
                date = f"{s['date'].strftime('%b')} {s['date'].day}, {s['date'].year}"
                story_image.write(path.parent / "preview.jpg", headline(s), tag, folder, story_section(s)[1], date,
                                  photo_file(s))
                image = SITE_URL + story_path(s).lstrip("/") + "preview.jpg"
            html_text = story_page(home, s, related, image, event if s is event_for else "")
            if not path.exists() or path.read_text("utf-8") != html_text:
                path.write_text(html_text, "utf-8")
            written.append((story_path(s).strip("/"), s))
    keep = {p for p, _ in written}
    for folder in ("deep-space-news", "human-spaceflight", "spacex", "future-of-space"):
        base = ROOT / folder
        if not base.exists():
            continue
        for d in base.iterdir():
            if d.is_dir() and STORY_FOLDER.match(d.name) and f"{folder}/{d.name}" not in keep:
                for f in d.iterdir():
                    f.unlink()
                d.rmdir()
    return written


CREDIT = ('    <p class="related-credit">Stories picked and summarized by OrbitAll with AI help; '
          'each links to its original source.</p>\n')


def deep_space_html(stories, more="", sid="deep-space", title="Deep space news",
                    intro="The Moon, Mars, the planets and beyond: the latest from missions "
                          "and telescopes exploring past Earth orbit.", extra=""):
    if not stories:
        return ""
    return (f'  <section class="deep-space" id="{sid}" aria-label="{esc(title)}">\n'
            f'    <h2 class="section-title">{esc(title)}</h2>\n'
            f'    <p class="section-intro">{esc(intro)}</p>\n'
            f'    <div class="news-grid">\n' + "\n".join(story_card(s) for s in stories) + "\n    </div>\n" + extra
            + (f'    <p class="see-all"><a href="{more}">See all deep space news →</a></p>\n' if more else "")
            + CREDIT + '  </section>')


def flags_for(launch):
    """Country flags for the rocket: its maker's country, else the launch company's."""
    rocket = (launch.get("rocket") or {}).get("configuration") or {}
    countries = ((rocket.get("manufacturer") or {}).get("country")
                 or (launch.get("launch_service_provider") or {}).get("country") or [])
    flags = []
    for c in countries:
        code = (c.get("alpha_2_code") or "").lower()
        if code and (FLAGS_DIR / f"{code}.svg").exists() and all(f["code"] != code for f in flags):
            flags.append({"code": code, "name": c.get("name") or code.upper()})
    return flags[:3]


def is_classified(launch):
    """Classified missions: tagged Government/Top Secret, or described as classified."""
    mission = launch.get("mission") or {}
    kind = mission.get("type") or ""
    if isinstance(kind, dict):
        kind = kind.get("name") or ""
    text = (mission.get("description") or "").lower()
    return "top secret" in kind.lower() or "classified" in text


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
        "streams": pick_streams(launch.get("vid_urls") or []),
        "flags": flags_for(launch),
        "classified": is_classified(launch),
    }


def card(l, finished=False):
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
    badge = '<span class="classified-badge">Classified mission</span> ' if l.get("classified") else ""
    desc = (f'\n        <p class="description">{badge}{esc(l["description"])}</p>'
            if (l["description"] or badge) else "")
    flags = "".join(f'<img class="flag" src="images/flags/{esc(f["code"])}.svg" alt="{esc(f["name"])}" '
                    f'title="{esc(f["name"])}" width="24" height="18" loading="lazy">'
                    for f in l.get("flags") or [])
    return f"""      <article class="launch-card" id="{esc(l["slug"])}"{' data-exact="1"' if exact else ''}>
        <h3 class="launch-name">{flags}<span class="launch-title notranslate" translate="no">{esc(l["name"])}</span></h3>
        <div class="details">
          <div>
            <div class="label">Launch date (NET)</div>
            <div class="value"><time{time_attrs}>{esc(when)}</time></div>
          </div>
          <div>
            <div class="label">Rocket</div>
            <div class="value notranslate" translate="no">{esc(l["rocket"])}</div>
          </div>
          <div>
            <div class="label">Provider</div>
            <div class="value notranslate" translate="no">{esc(l["provider"])}</div>
          </div>
          <div>
            <div class="label">Status</div>
            <div class="value"><span class="status {status_class}">{esc(l["status"])}</span></div>
          </div>
          <div>
            <div class="label">Launch site</div>
            <div class="value">{esc(pad)}</div>
          </div>{orbit}
        </div>{desc}{landing_html(l)}{watch_html(l, finished)}{news_html(l)}
      </article>"""


# Statuses that mean a launch is still ahead (everything else is a result)
PENDING = {"go", "tbd", "tbc", "hold"}


def is_finished(l, now):
    """True for launches that already happened (success, failure, deployed...)."""
    dt = parse_time(l["net"])
    if dt is None or dt > now:
        return False
    return l["status_abbrev"].lower() not in PENDING and l["status_abbrev"].lower() != "in flight"


def recent_html(recent, title="Recent launches", more=""):
    if not recent:
        return ""
    cards = "\n".join(card(l, finished=True) for l in recent)
    return (f'  <section class="recent" id="recent" aria-label="Recent launches">\n'
            f'    <h2 class="section-title">{esc(title)}</h2>\n'
            f'    <div class="launches">\n{cards}\n    </div>\n'
            + (f'    <p class="see-all"><a href="{more}">See all recent launches →</a></p>\n' if more else "")
            + '  </section>')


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


def json_ld(launches, name="Upcoming rocket launches", page_url=SITE_URL):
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
                "url": f'{page_url}#{l["slug"]}',
            },
        })
    data = {"@context": "https://schema.org", "@type": "ItemList",
            "name": name, "itemListElement": events}
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


SPACEX_TITLE = "SpaceX News: Starship, Starlink &amp; Next Launch | OrbitAll"
SPACEX_DESC = ("SpaceX news as it happens: Starship flights, the Artemis Moon lander, Starlink and Starmind, why each step matters, and when the next SpaceX launch is.")
# "What SpaceX is building" on the SpaceX page: name, text, link text, link
SPACEX_PROJECTS = [
    ("Starship", "The largest rocket ever flown, built so that every part comes back and flies again. In December 2026, "
     "SpaceX caught both halves on one mission for the first time.", "Starship launches and guide", "/rockets/starship/"),
    ("Starlink Mobile", "Phone service straight from satellites to the phone you already have. A much bigger version is "
     "planned, and it depends on Starship to launch it.", "Starlink Mobile, explained", "/future-of-space/starlink-mobile/"),
    ("Starmind", "A plan for up to 1 million satellites that would run AI computers in orbit on sunlight. "
     "SpaceX aims to launch the first ones in 2027.", "Space data centers, explained", "/future-of-space/space-data-centers/"),
    ("The Moon lander", "NASA picked a version of Starship to land astronauts on the Moon. First, SpaceX has to show "
     "it can refuel one ship from another in orbit.", "Moon Base news", "/future-of-space/#moon-base"),
]
PAGES = [("../", "All launches"), ("../spacex/", "SpaceX"),
         ("../human-spaceflight/", "Human spaceflight"),
         ("../deep-space-news/", "Deep space news"),
         ("../future-of-space/", "Future of Space"), ("../recent-launches/", "Recent launches")]


def nav_html(current):
    """Buttons under the logo on a sub-page; the page you're on is marked."""
    mark = ' aria-current="page"'
    links = "\n".join(f'    <a href="{h}"{mark if h == current else ""}>{t}</a>' for h, t in PAGES)
    return f'  <nav class="jump-nav" aria-label="Pages">\n{links}\n  </nav>'


def subpage(home, folder, title, desc, subtitle, blocks, drop=()):
    """A page one folder down, made from the finished home page so it shares its design.
    blocks: BUILD block name -> new content. drop: regexes of home-page parts to leave out."""
    url = SITE_URL + folder + "/"
    page = home
    for name, content in {"FUTURES": "", "EVENT": "", **blocks}.items():
        page = replace_block(page, name, content)
    for pat in drop:
        page, n = re.subn(pat, "", page, count=1, flags=re.S)
        if not n:
            sys.exit(f"{folder} page: could not find {pat}")
    subs = [
        (r"<title>.*?</title>", f"<title>{title}</title>"),
        (r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">'),
        (r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">'),
        (r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{title}">'),
        (r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{desc}">'),
        (r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">'),
        (r'<span class="subtitle">.*?</span>', f'<span class="subtitle">{subtitle}</span>'),
        (r'  <nav class="jump-nav" aria-label="Sections">.*?</nav>', nav_html(f"../{folder}/")),
    ]
    for pat, rep in subs:
        page, n = re.subn(pat, lambda m: rep, page, count=1, flags=re.S)
        if not n:
            sys.exit(f"{folder} page: could not find {pat}")
    # The page lives one folder down, so local images and page links need ../
    # (rocket pages are two folders down and use addresses from the top of the site)
    up = "/" if "/" in folder else "../"
    page = re.sub(r'(src|srcset|href)="images/', rf'\1="{up}images/', page)
    page = re.sub(r'href="(\.\./)?(spacex|human-spaceflight|deep-space-news|future-of-space|recent-launches)/"', rf'href="{up}\2/"', page)
    if up == "/":
        page = page.replace('<a href="../">', '<a href="/">')
    return page


def is_spacex(l):
    return "spacex" in (l.get("provider") or "").lower()


def spacex_page(home, upcoming, recent, now, stamp, readable, stories=(), futures=(), more=None):
    """The SpaceX page: news and innovation first, then only the next SpaceX launch."""
    up = [l for l in upcoming if is_spacex(l)]
    dated = [l for l in up if l["precision"] in EXACT | NEAR_EXACT and (parse_time(l["net"]) or now) > now]
    nxt = (dated or up)[:1]
    news = [s for s in stories if s["topic"] == "SpaceX"] + [s for s in futures if "SpaceX" in s["summary"]]
    news = sorted(news, key=lambda s: s["date"], reverse=True)[:12]
    cards = "\n".join(story_card(s, (s["mission"],)) for s in news)
    projects = "\n".join(
        f'      <article class="news-card">\n        <h3 class="news-title">{esc(name)}</h3>\n'
        f'        <p class="news-summary">{esc(text)}</p>\n'
        f'        <p class="news-more"><a href="{link}">{esc(label)} →</a></p>\n      </article>'
        for name, text, label, link in SPACEX_PROJECTS)
    body = ((f'  <section class="deep-space spacex-news" id="spacex-news" aria-label="Latest SpaceX news">\n'
             f'    <h2 class="section-title">Latest SpaceX news</h2>\n'
             f'    <div class="news-grid lead-first">\n{cards}\n    </div>\n{more_html(more or {}, ["SpaceX"])}{CREDIT}  </section>\n' if news else "")
            + f'  <section class="deep-space spacex-news" id="projects" aria-label="What SpaceX is building">\n'
              f'    <h2 class="section-title">What SpaceX is building</h2>\n'
              f'    <div class="news-grid pairs">\n{projects}\n    </div>\n  </section>')
    page = subpage(home, "spacex", SPACEX_TITLE, SPACEX_DESC,
                   "<strong>SpaceX news and innovation:</strong> what SpaceX is building, why it matters, "
                   "and its next launch", {
        "LAUNCHES": "\n".join(card(l) for l in nxt)
                    or '      <p class="section-intro">No SpaceX launch is scheduled right now.</p>',
        "RECENT": "", "DEEPSPACE": body,
        "COUNTDOWN": "    " + countdown_html(nxt, now).replace("Next launch", "Next SpaceX launch"),
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(news)} SpaceX stories',
        "JSONLD": news_jsonld(news, "SpaceX news"),
        "ROCKETS": "", "TOPICS": "",
    }, (SECOND_SIGNUP,))
    # The next launch goes below the news: move the countdown and the launch card down
    moved = []
    for pat in NO_UPCOMING:
        part = re.search(pat, page, re.S)
        moved.append(part.group(0))
        page = page.replace(part.group(0), "", 1)
    count, main = moved
    main = main.replace('<h2 class="section-title">Rocket launch schedule: upcoming launches</h2>', "", 1)
    links = ('  <nav class="rocket-links" aria-label="More launches">\n      <span>More launches:</span>\n'
             '      <a href="/">All upcoming</a>\n      <a href="/rockets/falcon-9/">Falcon 9</a>\n'
             '      <a href="/rockets/starship/">Starship</a>\n    </nav>\n')
    if not dated:
        count = ""
    end = "<!-- /BUILD:DEEPSPACE -->\n"
    return page.replace(end, end + '\n  <h2 class="section-title next-spacex" id="next-launch">Next SpaceX launch</h2>\n'
                        + count + main + links, 1)


NEWS_TOPICS = ["Moon", "Mars", "Planets", "Asteroids & comets", "Sun", "Telescopes", "Exoplanets",
               "Deep space"]
NEWS_TITLE = "Deep Space News: Moon, Mars &amp; Beyond | OrbitAll"
NEWS_DESC = ("The latest discoveries from the Moon, Mars, the planets, asteroids, the Sun and the big telescopes. We read the coverage and link the best reports on each.")
RECENT_TITLE = "Recent Rocket Launches &amp; Results | OrbitAll"
RECENT_DESC = ("How every rocket launch of the past two weeks went: successes, failures, what each one carried and why the mission matters, from SpaceX to China and Europe.")
# Home-page parts the news and results pages leave out (they have no upcoming launches)
NO_UPCOMING = (r'  <section class="countdown-box".*?</section>\n', r'  <main>.*?</main>\n')


def news_jsonld(stories, name="Deep space news"):
    items = [{"@type": "ListItem", "position": i,
              "url": (SITE_URL + story_path(s).lstrip("/")) if story_path(s) else s["articles"][0]["url"],
              "name": headline(s)} for i, s in enumerate(stories, 1)]
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": name,
            "itemListElement": items}
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def news_page(home, stories, stamp, readable, more=None):
    return subpage(home, "deep-space-news", NEWS_TITLE, NEWS_DESC,
                   "<strong>Deep space news:</strong> the latest from the Moon, Mars, the planets and beyond, "
                   "with links to every source", {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "",
        "DEEPSPACE": f'    <p class="explainer-link"><a href="/{WEBB_FOLDER}/">James Webb Telescope news →</a></p>\n'
                     + deep_space_html(stories, extra=more_html(more or {}, NEWS_TOPICS)),
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(stories)} stories',
        "JSONLD": news_jsonld(stories),
    }, NO_UPCOMING)


# ---- Human spaceflight: human-spaceflight/ (from the same news/*.json files) --------
HUMAN = "Human spaceflight"
HUMAN_FOLDER = "human-spaceflight"
HUMAN_TITLE = "Human Spaceflight News: Astronauts &amp; Stations | OrbitAll"
HUMAN_DESC = ("What's happening with astronauts: spacewalks, the ISS, China's Tiangong, new crew ships and private stations, with the best reports on each story.")
HUMAN_INTRO = ("Astronauts, spacewalks, space stations and the ships that carry people: "
               "what is happening with the people living and working in space.")


def spacex_teaser(stories):
    """One card on the home page, before Deep space news: the newest SpaceX story."""
    if not stories:
        return ""
    return ('  <section class="deep-space" id="spacex" aria-label="SpaceX">\n'
            '    <h2 class="section-title">SpaceX</h2>\n'
            '    <p class="section-intro">Starship, reusable rockets and the road to the Moon and Mars: '
            'what SpaceX is building and why it matters.</p>\n'
            f'    <div class="news-grid teaser">\n{story_card(stories[0])}\n    </div>\n'
            '    <p class="see-all"><a href="spacex/">See all SpaceX stories →</a></p>\n'
            '  </section>\n')


def human_teaser(stories):
    """One card on the home page: the newest Human spaceflight story."""
    if not stories:
        return ""
    return (f'  <section class="deep-space" id="human-spaceflight" aria-label="{HUMAN}">\n'
            f'    <h2 class="section-title">{HUMAN}</h2>\n'
            f'    <p class="section-intro">{esc(HUMAN_INTRO)}</p>\n'
            f'    <div class="news-grid teaser">\n{story_card(stories[0])}\n    </div>\n'
            f'    <p class="see-all"><a href="{HUMAN_FOLDER}/">See all human spaceflight stories →</a></p>\n'
            f'  </section>\n')


def human_page(home, stories, stamp, readable, more=None):
    lists = more_html(more or {}, [HUMAN])
    body = (deep_space_html(stories, sid="human-news", title="Latest human spaceflight news",
                            intro=HUMAN_INTRO, extra=lists)
            or f'  <section class="deep-space" id="human-news">\n    <p class="section-intro">New stories are on the way.</p>\n{lists}  </section>')
    return subpage(home, HUMAN_FOLDER, HUMAN_TITLE, HUMAN_DESC,
                   "<strong>Human spaceflight:</strong> astronauts, spacewalks and space stations, "
                   "with links to every source", {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "", "DEEPSPACE": body,
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(stories)} stor{"y" if len(stories) == 1 else "ies"}',
        "JSONLD": news_jsonld(stories, "Human spaceflight news"),
    }, NO_UPCOMING + (SECOND_SIGNUP,))


# ---- James Webb news: deep-space-news/james-webb/ (from the same news/*.json files) ----
WEBB_FOLDER = "deep-space-news/james-webb"
WEBB_TITLE = "James Webb Telescope News: Latest Discoveries | OrbitAll"
WEBB_DESC = ("The latest James Webb Space Telescope discoveries: the first stars, distant galaxies, black holes and new worlds, with the best reports on each find.")
WEBB_DAYS = 365              # Webb stories stay on their own page this long
WEBB_ABOUT = ("The James Webb Space Telescope is the largest telescope ever sent to space. It launched on "
              "December 25, 2021, and circles the Sun about 1.5 million km (1 million miles) from Earth. It sees "
              "infrared light, which lets it look through dust and back to some of the first galaxies.")
WEBB_SOURCE = "https://science.nasa.gov/mission/webb/"


def is_webb(s):
    return "webb" in f'{s["mission"]} {s["summary"]}'.lower()


def webb_page(home, stories, stamp, readable):
    body = ('    <p class="explainer-link"><a href="/deep-space-news/">← All deep space news</a></p>\n'
            + deep_space_html(stories, sid="webb-news", title="Latest James Webb Telescope news",
                              intro="What Webb has found lately, newest first.")
            + '\n  <section class="rocket-guide" aria-label="About the James Webb Space Telescope">\n'
              '    <h2 class="section-title">What is the James Webb Space Telescope?</h2>\n'
              f'    <div class="guide-box">\n      <p>{esc(WEBB_ABOUT)}</p>\n'
              f'      <p class="related-credit">Facts from <a href="{WEBB_SOURCE}" target="_blank" rel="noopener">NASA</a>. '
              'Written by OrbitAll with AI help.</p>\n    </div>\n  </section>')
    return subpage(home, WEBB_FOLDER, WEBB_TITLE, WEBB_DESC,
                   "<strong>James Webb Telescope news:</strong> the latest discoveries, "
                   "with links to every source", {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "", "DEEPSPACE": body,
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(stories)} Webb stor{"y" if len(stories) == 1 else "ies"}',
        "JSONLD": news_jsonld(stories, "James Webb Space Telescope news"),
    }, NO_UPCOMING + (SECOND_SIGNUP,))


def recent_page(home, recent, stamp, readable):
    return subpage(home, "recent-launches", RECENT_TITLE, RECENT_DESC,
                   "<strong>Recent rocket launches:</strong> every launch from the last two weeks and "
                   "how it went, with mission briefings and news", {
        "LAUNCHES": "", "DEEPSPACE": "", "COUNTDOWN": "",
        "RECENT": recent_html(recent),
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(recent)} launches in the last {RECENT_DAYS} days',
        "JSONLD": "",
    }, NO_UPCOMING)


# ---- Future of Space: future-of-space/ and its explainer pages ------------------
FUTURES_TITLE = "Future of Space: Projects Changing Life on Earth | OrbitAll"
FUTURES_DESC = ("The space projects that could change life on Earth: data centers in orbit, phone service from satellites, space defense, the Moon Base and space junk.")
SECOND_SIGNUP = r'  <section class="newsletter newsletter-second".*?</section>\n'


def load_futures(now):
    data = json.loads(FUTURES_FILE.read_text("utf-8"))
    return data["categories"], data["explainers"], load_news(now, NEWS_PAGE_DAYS, NEWS_PAGE_MAX, FUTURES_DIR)


def futures_teaser(stories):
    """One card on the home page: the newest Future of Space story."""
    if not stories:
        return ""
    return (f'  <section class="deep-space futures" id="future-of-space" aria-label="Future of Space">\n'
            f'    <h2 class="section-title">Future of Space</h2>\n'
            f'    <p class="section-intro">Space projects that will change life on Earth, from data centers in orbit to a base on the Moon.</p>\n'
            f'    <div class="news-grid teaser">\n{story_card(stories[0])}\n    </div>\n'
            f'    <p class="see-all"><a href="future-of-space/">See all Future of Space stories →</a></p>\n'
            f'  </section>')


def futures_page(home, categories, explainers, stories, stamp, readable, more=None):
    chips = "\n".join(f'      <a href="#{c["id"]}">{esc(c["short"])}</a>' for c in categories)
    parts = [f'    <nav class="rocket-links" aria-label="Topics">\n      <span>Jump to:</span>\n{chips}\n    </nav>']
    for c in categories:
        mine = [s for s in stories if s["topic"] == c["name"]]
        guide = "".join(f'    <p class="explainer-link"><a href="/future-of-space/{e["slug"]}/">{esc(e["button"])} →</a></p>\n'
                        for e in explainers if e["category"] == c["name"])
        cards = "\n".join(story_card(s, (s["mission"],)) for s in mine)
        body = f'    <div class="news-grid">\n{cards}\n    </div>\n' if mine else '    <p class="section-intro">New stories are on the way.</p>\n'
        parts.append(f'  <section class="deep-space futures" id="{c["id"]}" aria-label="{esc(c["name"])}">\n'
                     f'    <h2 class="section-title">{esc(c["name"])}</h2>\n'
                     f'    <p class="section-intro">{esc(c["about"])}</p>\n{guide}{body}{more_html(more or {}, [c["name"]], label=False)}  </section>')
    return subpage(home, "future-of-space", FUTURES_TITLE, FUTURES_DESC,
                   "<strong>Future of Space:</strong> what tomorrow's rocket launches will make possible, "
                   "from space data centers to a Moon base, and how it could change your life on Earth", {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "",
        "DEEPSPACE": "\n".join(parts) + "\n" + CREDIT.rstrip("\n"),
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(stories)} stories',
        "JSONLD": news_jsonld(stories, "Future of Space"),
    }, NO_UPCOMING + (SECOND_SIGNUP,))


def explainer_page(home, e, categories, stories, stamp, readable):
    cat = next(c for c in categories if c["name"] == e["category"])
    facts = "\n".join(f'        <div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in e["facts"])
    paras = "\n".join(f'      <p>{esc(p)}</p>' for p in e["intro"])
    qa = "\n".join(f'      <h3>{esc(q)}</h3>\n      <p>{esc(a)}</p>' for q, a in e["faq"])
    see = " · ".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in e["see"])
    sources = ", ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a>' for t, u in e["sources"])
    related = [s for s in stories if s["topic"] == e["category"]][:6]
    news = (f'  <section class="deep-space futures" aria-label="Latest news">\n    <h2 class="section-title">Latest news</h2>\n'
            f'    <div class="news-grid">\n' + "\n".join(story_card(s, (s["mission"],)) for s in related) + "\n    </div>\n"
            f'    <p class="see-all"><a href="/future-of-space/#{cat["id"]}">See all of {esc(cat["name"])} →</a></p>\n  </section>') if related else ""
    body = (f'  <section class="rocket-guide" aria-label="{esc(e["name"])}">\n'
            f'    <p class="explainer-link"><a href="/future-of-space/">← Future of Space</a></p>\n'
            f'    <h2 class="section-title">{esc(e["heading"])}</h2>\n'
            f'    <div class="guide-box">\n{paras}\n      <dl class="rocket-facts">\n{facts}\n      </dl>\n    </div>\n'
            f'    <h2 class="section-title">Common questions</h2>\n'
            f'    <div class="guide-box rocket-faq">\n{qa}\n      <p>See also: {see}</p>\n'
            f'      <p class="related-credit">Facts from {sources}. Written by OrbitAll with AI help.</p>\n    </div>\n'
            f'  </section>\n{news}')
    return subpage(home, f"future-of-space/{e['slug']}", e["title"].replace("&", "&amp;"), esc(e["desc"]),
                   f'<strong>{esc(e["name"])}, explained:</strong> {esc(e["subtitle"])}', {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "", "DEEPSPACE": body,
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>',
        "JSONLD": "",
    }, NO_UPCOMING + (SECOND_SIGNUP,))


# ---- About: about/ (who publishes OrbitAll and how; Google News asks for this) ----
ABOUT_TITLE = "About OrbitAll: How Our Space News Is Made | OrbitAll"
ABOUT_DESC = ("Who runs OrbitAll, how each story is picked and written, the rules we follow, how to reach us "
              "and how to report a mistake.")
ABOUT_SECTIONS = [
    ("What OrbitAll is", [
        "OrbitAll is an independent space news and launch site published by Thomas Troxell. It lists every upcoming rocket launch with a live "
        "countdown and where to watch, and covers SpaceX, astronauts and space stations, deep space exploration "
        "and the space projects that could change life on Earth."]),
    ("How stories are picked", [
        "We read the coverage of each subject so readers don't have to, then link the 1 to 3 reports that explain it "
        "best: usually the space agency, mission team or university first, then reporting that adds what it means "
        "and what outside experts say.",
        "Each subject is covered once. It is covered again only when something real changes: a new result, a "
        "failure, a decision or an outcome."]),
    ("How stories are written", [
        "Each story is a short summary in our own words and The Big Picture, a line on why it matters, with links "
        "to the original reporting. Stories are researched and written with AI help (Claude, made by Anthropic), "
        "following OrbitAll's written rules. Every fact comes from a source we link, and the sources are checked "
        "before a story is published."]),
    ("Our rules", [
        "Facts and reporting only. We never link opinion pieces, editorials, sponsored posts or a group's own "
        "campaign material, so readers can form their own views.",
        "When a claim isn't settled, the story says who makes it. On disputed subjects we give each side's account "
        "and take no position.",
        "No hype, no clickbait, and no paid placements."]),
    ("Corrections", [
        "If a story gets something wrong, please tell us (see Contact below). We fix the story as soon as we have checked it."]),
    ("Where the launch data comes from", [
        "Launch times and results come from The Space Devs Launch Library 2 and are updated every hour. Launch "
        "dates often move, so check the status before you plan around one."]),
]
ABOUT_PUBLISHER = "Thomas Troxell"
# The contact email is not kept in this file. The owner sets it as the GitHub repository variable
# ORBITALL_CONTACT_EMAIL (Settings > Secrets and variables > Actions > Variables), and the workflow passes it in.
ABOUT_EMAIL = os.environ.get("ORBITALL_CONTACT_EMAIL", "").strip()
SOCIAL_LINKS = ('<a href="https://x.com/OrbitAll88" target="_blank" rel="me noopener">X</a>, '
                '<a href="https://bsky.app/profile/orbit-all.bsky.social" target="_blank" rel="me noopener">Bluesky</a> or '
                '<a href="https://www.facebook.com/profile.php?id=61598098956799" target="_blank" rel="me noopener">Facebook</a>')
ABOUT_CONTACT = (f'Publisher: {ABOUT_PUBLISHER}. Email <a href="mailto:{esc(ABOUT_EMAIL)}">{esc(ABOUT_EMAIL)}</a> for questions, '
                 f'tips and corrections, or reach us on {SOCIAL_LINKS}.' if ABOUT_EMAIL else
                 f'Publisher: {ABOUT_PUBLISHER}. For questions, tips and corrections, reach us on {SOCIAL_LINKS}.')


def about_page(home, stamp, readable):
    parts = []
    for heading, paras in ABOUT_SECTIONS:
        parts.append(f'    <h2 class="section-title">{esc(heading)}</h2>\n    <div class="guide-box">\n'
                     + "\n".join(f"      <p>{esc(x)}</p>" for x in paras) + "\n    </div>")
    parts.append(f'    <h2 class="section-title">Contact</h2>\n    <div class="guide-box">\n      <p>{ABOUT_CONTACT}</p>\n'
                 f'      <p>Follow new stories in a news reader such as Feedly with our <a href="/feed.xml">RSS feed</a>.</p>\n    </div>')
    body = '  <section class="rocket-guide" id="about-orbitall" aria-label="About OrbitAll">\n' + "\n".join(parts) + "\n  </section>"
    data = {"@context": "https://schema.org", "@type": "NewsMediaOrganization", "name": "OrbitAll", "url": SITE_URL,
            "logo": SITE_URL + "images/orbitall-logo.png",
            "sameAs": ["https://x.com/OrbitAll88", "https://bsky.app/profile/orbit-all.bsky.social",
                       "https://www.facebook.com/profile.php?id=61598098956799"],
            "publishingPrinciples": SITE_URL + "about/", "correctionsPolicy": SITE_URL + "about/",
            "founder": {"@type": "Person", "name": ABOUT_PUBLISHER}}
    if ABOUT_EMAIL:
        data["email"] = ABOUT_EMAIL
        data["contactPoint"] = {"@type": "ContactPoint", "contactType": "editorial", "email": ABOUT_EMAIL}
    jsonld = '<script type="application/ld+json">\n' + json.dumps(data, indent=1) + "\n</script>"
    return subpage(home, "about", ABOUT_TITLE, ABOUT_DESC,
                   "<strong>About OrbitAll:</strong> who we are, how stories are made and how to reach us", {
        "LAUNCHES": "", "RECENT": "", "COUNTDOWN": "", "DEEPSPACE": body,
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>',
        "JSONLD": jsonld,
    }, NO_UPCOMING + (SECOND_SIGNUP,))


# ---- Rocket pages: rockets/<slug>/ ------------------------------------------
def load_guides():
    return json.loads(GUIDES_FILE.read_text("utf-8")) if GUIDES_FILE.exists() else []


def guide_for(l, guides):
    rocket = (l.get("rocket") or "").lower()
    return next((g for g in guides if any(m in rocket for m in g["match"])), None)


HISTORY_FIELDS = ("id", "slug", "name", "net", "precision", "status", "status_abbrev", "rocket",
                  "provider", "location", "description", "classified", "why", "landing")


def update_history(finished, guides, own, shared, live=True):
    """Remember every finished launch of a rocket that has a page. The first live run also
    asks the launch service for its latest 100 past launches, so new pages don't start empty."""
    try:
        saved = json.loads(HISTORY_FILE.read_text("utf-8"))
    except Exception:
        saved = {"backfilled": False, "launches": {}}
    known = saved["launches"]
    if live and not saved["backfilled"]:
        try:
            old = [simplify(x) for x in fetch(BACKFILL_URL).get("results", [])]
            for l in old:
                apply_briefing(l, own, shared)
            finished = old + list(finished)      # today's data wins
            saved["backfilled"] = True
        except Exception as err:
            print(f"Past launches unavailable this time: {err}")
    for l in finished:
        if l.get("id") and l.get("net") and guide_for(l, guides):
            known[l["id"]] = {k: l.get(k) for k in HISTORY_FIELDS}
    HISTORY_FILE.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", "utf-8")
    return sorted(known.values(), key=lambda l: l["net"], reverse=True)


def rocket_links(guides, current="", label="Browse by rocket"):
    links = "\n".join(f'      <a href="/rockets/{g["slug"]}/"'
                      + (' aria-current="page"' if g["slug"] == current else "")
                      + f'>{esc(g["name"])}</a>' for g in guides)
    return (f'    <nav class="rocket-links" aria-label="{esc(label)}">\n'
            f'      <span>{esc(label)}:</span>\n{links}\n    </nav>')


def topic_links(categories, explainers):
    """Home page row for pages and topics without a button at the top, so every page is one tap away."""
    row = [(f"/{WEBB_FOLDER}/", "James Webb Telescope")]
    row += [(f"/future-of-space/#{c['id']}", c["short"]) for c in categories]
    row += [(f"/future-of-space/{e['slug']}/", e["button"].replace(",", "")) for e in explainers]
    links = "\n".join(f'      <a href="{href}">{esc(text)}</a>' for href, text in row)
    return ('    <nav class="rocket-links" aria-label="Browse by topic">\n'
            f'      <span>Browse by topic:</span>\n{links}\n    </nav>')


def next_sentence(g, upcoming):
    """The question people type into Google, answered in one sentence."""
    name = esc(g["name"])
    for l in upcoming:
        dt = parse_time(l["net"])
        if dt and l["precision"] in EXACT | NEAR_EXACT:
            mission = esc(l["mission"] or l["name"].split("|")[-1].strip())
            when = (f'<time datetime="{esc(l["net"])}" data-precision="{esc(l["precision"])}">'
                    f'{esc(describe_when(dt, l["precision"]))}</time>')
            place = f', from {esc(l["location"])}' if l["location"] else ""
            sure = "" if l["status_abbrev"].lower() == "go" else " The date is not confirmed yet."
            return f'The next {name} launch is <strong>{mission}</strong>: {when}{place}.{sure}'
    for l in upcoming:
        dt = parse_time(l["net"])
        if dt:      # only a day, month or season is known
            mission = esc(l["mission"] or l["name"].split("|")[-1].strip())
            place = f', from {esc(l["location"])}' if l["location"] else ""
            return (f'The next {name} launch is <strong>{mission}</strong>, expected '
                    f'{"in " if l["precision"] == "Month" else ""}{esc(describe_when(dt, l["precision"]))}{place}. No exact time is set yet.')
    return f'No {name} launch has a confirmed time yet. This page updates every hour.'


def spotlight_for(g, past):
    """The guide's "spotlight" (page title, latest result, what's next) is about one flight.
    It drops off by itself once a newer launch of that rocket has a result."""
    s = g.get("spotlight")
    return s if s and past and past[0]["id"] == s["launch_id"] else None


def answer_html(g, up, past, spot):
    """The answer people came for, at the very top of a rocket page."""
    name = esc(g["name"])
    rows = [f'    <p>{next_sentence(g, up)}</p>']
    first = next((l for l in up if landing_sentences(l)), None)
    if first:
        rows.append("    " + landing_html(first, "").strip())
    if spot:
        rows.insert(0, f'    <h2>{esc(spot["result_heading"])}</h2>\n    <p>{esc(spot["result"])}</p>'
                       f'{landing_html(past[0], "    ")}\n    <h2>Next {name} launch</h2>')
        rows.append(f'    <p class="answer-more"><a href="#whats-next">{esc(spot["next_heading"])} ↓</a></p>')
    else:
        rows.insert(0, f'    <h2>Next {name} launch</h2>')
        if past and landing_sentences(past[0]):     # just flown, and no spotlight written yet
            mission = past[0]["name"].split("|", 1)[-1].strip()
            rows.insert(0, f'    <h2>{esc(mission)}: landing</h2>{landing_html(past[0], "    ")}')
    return f'  <section class="answer-box" aria-label="Next {name} launch">\n' + "\n".join(rows) + "\n  </section>\n\n"


def whats_next_html(spot):
    items = "\n".join(f'      <h3>{esc(h)}</h3>\n      <p>{esc(t)}</p>' for h, t in spot["next"])
    sources = ", ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a>' for t, u in spot["sources"])
    return (f'  <section class="rocket-guide" id="whats-next" aria-label="{esc(spot["next_heading"])}">\n'
            f'    <h2 class="section-title">{esc(spot["next_heading"])}</h2>\n'
            f'    <div class="guide-box rocket-faq">\n{items}\n'
            f'      <p class="related-credit">As of {esc(spot["as_of"])}. Facts from {sources}. '
            f'Written by OrbitAll with AI help.</p>\n    </div>\n  </section>\n')


def rocket_guide_html(g, upcoming):
    name = esc(g["name"])
    facts = "\n".join(f'        <div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in g["facts"])
    faq = [(f"When is the next {g['name']} launch?", next_sentence(g, upcoming)),
           (f"How can I watch a {g['name']} launch?" if g["name"][0] not in "AE" else f"How can I watch an {g['name']} launch?",
            "Use the Watch buttons on each launch above. They appear as soon as a stream is announced, "
            "often only a day or two before liftoff.")]
    if any("watch" in q.lower() for q, _ in g["faq"]):
        faq.pop()
    faq += [(q, esc(a)) for q, a in g["faq"]]
    qa = "\n".join(f'      <h3>{esc(q)}</h3>\n      <p>{a}</p>' for q, a in faq)
    sources = ", ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a>' for t, u in g["sources"])
    paras = "\n".join(f'      <p>{esc(p)}</p>' for p in g["intro"])
    return (f'  <section class="rocket-guide" aria-label="About {name}">\n'
            f'    <h2 class="section-title">About {name}</h2>\n'
            f'    <div class="guide-box">\n{paras}\n      <dl class="rocket-facts">\n{facts}\n      </dl>\n    </div>\n'
            f'    <h2 class="section-title">Common questions</h2>\n'
            f'    <div class="guide-box rocket-faq">\n{qa}\n'
            f'      <p class="related-credit">Facts from {sources}. Written by OrbitAll with AI help.</p>\n    </div>\n'
            f'  </section>')


def rocket_history_html(g, history):
    rows = []
    for l in history[:HISTORY_SHOWN]:
        dt = parse_time(l["net"])
        cls = STATUS_CLASS.get((l["status_abbrev"] or "").lower(), "status-other")
        mission = l["name"].split("|", 1)[-1].strip()
        version = f' <span class="related-meta">{esc(l["rocket"])}</span>' if g["slug"] in ("long-march", "ariane-6") else ""
        note = (f'\n        <p>{esc(l["why"])}</p>' if l.get("why") else "") + landing_html(l)
        rows.append(f'      <li>\n        <div><strong class="notranslate" translate="no">{esc(mission)}</strong>{version}'
                    f' <span class="status {cls}">{esc(l["status"])}</span></div>\n'
                    f'        <div class="related-meta">{dt.strftime("%b")} {dt.day}, {dt.year} · {esc(l["location"])}</div>{note}\n'
                    f'      </li>')
    body = ('    <div class="guide-box"><ul class="rocket-history">\n' + "\n".join(rows) + "\n    </ul></div>\n" if rows else
            '    <p class="section-intro">Results appear here after the next launch.</p>\n')
    return (f'  <section class="recent" id="recent" aria-label="Past launches">\n'
            f'    <h2 class="section-title">Past {esc(g["name"])} launches and results</h2>\n{body}  </section>')


def rocket_page(home, g, guides, upcoming, history, now, stamp, readable):
    name = esc(g["name"])
    up = [l for l in upcoming if guide_for(l, [g])]
    past = [l for l in history if guide_for(l, [g])]
    plural = "rockets" if g["slug"] == "long-march" else "rocket"
    desc = (f"When is the next {name} launch? Live countdown in your time zone, every upcoming {name} launch, "
            f"where to watch, past results and what the {plural} {'do' if plural == 'rockets' else 'does'}.")
    title = f"{name} Launch Schedule: Next Launch &amp; Results | OrbitAll"
    spot = spotlight_for(g, past)
    if spot:
        title, desc = esc(spot["title"]), esc(spot["desc"])
    drop = [r'  <section class="newsletter newsletter-second".*?</section>\n']
    if not any(l["precision"] in EXACT | NEAR_EXACT for l in up):
        drop.append(NO_UPCOMING[0])
    page = subpage(home, f"rockets/{g['slug']}", title, desc,
                   f"<strong>{name} launch schedule:</strong> every upcoming launch of {esc(g['maker'])}'s {name} {plural}, "
                   f"with live countdowns, where to watch and past results", {
        "LAUNCHES": "\n".join(card(l) for l in up),
        "RECENT": rocket_history_html(g, past),
        "DEEPSPACE": (whats_next_html(spot) if spot else "") + rocket_guide_html(g, up),
        "COUNTDOWN": "    " + countdown_html(up, now).replace("Next launch", f"Next {name} launch"),
        "UPDATED": f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                   f' • {len(up)} upcoming {name} launch{"" if len(up) == 1 else "es"}',
        "JSONLD": "",
        "ROCKETS": rocket_links(guides, g["slug"], "Rockets"), "TOPICS": "",
    }, drop)
    # The answer goes right under the logo, above the page buttons and the newsletter box
    nav = '  <nav class="jump-nav" aria-label="Pages">'
    if nav not in page:
        sys.exit(f"{g['slug']} page: could not find the page buttons")
    page = page.replace(nav, answer_html(g, up, past, spot) + nav, 1)
    return page.replace('<h2 class="section-title">Rocket launch schedule: upcoming launches</h2>',
                        f'<h2 class="section-title">Upcoming {name} launches</h2>', 1)


def replace_block(page, name, content):
    pattern = re.compile(rf"(<!-- BUILD:{name} -->)(.*?)(<!-- /BUILD:{name} -->)", re.S)
    if not pattern.search(page):
        sys.exit(f"index.html is missing the BUILD:{name} markers")
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(3)}", page, count=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-file", help="use a saved API response instead of fetching")
    parser.add_argument("--news-file", help="use a saved news response instead of fetching (testing)")
    args = parser.parse_args()

    try:
        raw = json.loads(Path(args.from_file).read_text("utf-8")) if args.from_file else fetch(API_URL)
    except Exception as err:  # keep the last good page
        sys.exit(f"Could not get launch data, leaving the site unchanged: {err}")

    results = list(raw.get("results", []))
    # Launches from the last RECENT_DAYS days stay on the site (results and after-launch news)
    try:
        if args.from_file:
            previous = raw.get("previous", [])
        else:
            since = (datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
            previous = fetch(PREVIOUS_URL.format(since=since)).get("results", [])
    except Exception as err:
        print(f"Recent launches unavailable this time: {err}")
        previous = []
    ids_seen = {r.get("id") for r in results}
    results += [r for r in previous if r.get("id") not in ids_seen]

    launches = [simplify(l) for l in results]
    if not launches:
        sys.exit("The API returned no launches, leaving the site unchanged.")
    own, shared = load_briefings()
    log = load_log()
    for l in launches:
        apply_briefing(l, own, shared)

    # Related news: never lets a news problem break the launch list
    ids = [l["id"] for l in launches if l["id"]]
    try:
        articles = (json.loads(Path(args.news_file).read_text("utf-8")).get("results", [])
                    if args.news_file else fetch_news(ids))
        news = group_news(articles, ids, opinion_filter(log))
    except Exception as err:
        print(f"News unavailable, keeping the previous articles: {err}")
        news = previous_news()
    for l in launches:
        l["news"] = news.get(l["id"], [])

    # Spacewalks: never let a problem here break the launch list
    try:
        found = raw.get("events", []) if args.from_file else fetch(EVENTS_URL).get("results", [])
        events = [x for x in map(simplify_event, found) if x]
    except Exception as err:
        print(f"Events unavailable, keeping the previous ones: {err}")
        events = previous_events()

    now = datetime.now(timezone.utc)
    global STORY_CUTOFF
    STORY_CUTOFF = now - timedelta(days=STORY_DAYS)
    fetch_photos(load_news(now, STORY_DAYS, 5000) + load_news(now, STORY_DAYS, 5000, FUTURES_DIR))
    upcoming = [l for l in launches if not is_finished(l, now)]
    recent = [l for l in launches if is_finished(l, now)]
    recent.sort(key=lambda l: l["net"] or "", reverse=True)   # newest first
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    readable = f"{now.strftime('%b')} {now.day}, {now.year}, {clock(now)} UTC"

    page = INDEX.read_text("utf-8")
    page = replace_block(page, "LAUNCHES", "\n".join(card(l) for l in upcoming))
    page = replace_block(page, "RECENT", recent_html(recent[:HOME_TEASER], more="recent-launches/"))
    # The home page's own buttons are part of the template, so add this one if it is missing
    if f'href="{HUMAN_FOLDER}/">' not in page.split("</nav>", 1)[0]:
        page = page.replace('    <a href="deep-space-news/">', f'    <a href="{HUMAN_FOLDER}/">{HUMAN}</a>\n    <a href="deep-space-news/">', 1)
    all_news = load_news(now, NEWS_PAGE_DAYS, 5000)
    human = [s for s in all_news if s["topic"] == HUMAN][:NEWS_PAGE_MAX]
    # SpaceX and Human spaceflight stories have their own pages, so they stay off Deep space news
    deep = [s for s in all_news if s["topic"] not in (HUMAN, "SpaceX")][:NEWS_PAGE_MAX]
    recent_deep = [s for s in deep if s["date"] >= now - timedelta(days=NEWS_DAYS)]
    page = replace_block(page, "DEEPSPACE", spacex_teaser([s for s in all_news if s["topic"] == "SpaceX"])
                         + deep_space_html(recent_deep[:HOME_TEASER], more="deep-space-news/"))
    categories, explainers, futures = load_futures(now)
    in_stories = {article_key(a["url"]) for s in load_news(now, 365, 5000) + load_news(now, 365, 5000, FUTURES_DIR)
                  for a in s["articles"]}
    more = more_articles(log, now, in_stories)
    page = replace_block(page, "FUTURES", human_teaser(human) + futures_teaser(futures))
    paged = load_news(now, STORY_DAYS, 5000) + load_news(now, STORY_DAYS, 5000, FUTURES_DIR)
    event = current_event(events, now)
    event_for = event_story(event, paged, now)
    page = replace_block(page, "EVENT", event_html(event, now, link=story_path(event_for) if event_for else ""))
    page = replace_block(page, "COUNTDOWN", "    " + countdown_html(upcoming, now))
    page = replace_block(page, "UPDATED",
                         f'    Updated <time id="updated-time" datetime="{stamp}">{readable}</time>'
                         f' • {len(upcoming)} upcoming launches')
    page = replace_block(page, "JSONLD", json_ld(upcoming))
    guides = load_guides()
    page = replace_block(page, "TOPICS", topic_links(categories, explainers))
    page = replace_block(page, "ROCKETS", rocket_links(guides))
    INDEX.write_text(page, "utf-8")
    for path, html_text in (
            (SPACEX_PAGE, spacex_page(page, upcoming, recent, now, stamp, readable,
                                      load_news(now, NEWS_PAGE_DAYS, NEWS_PAGE_MAX), futures, more)),
            (NEWS_PAGE, news_page(page, deep, stamp, readable, more)),
            (ROOT / HUMAN_FOLDER / "index.html", human_page(page, human, stamp, readable, more)),
            (ROOT / WEBB_FOLDER / "index.html",
             webb_page(page, [s for s in load_news(now, WEBB_DAYS, 1000) if is_webb(s)][:NEWS_PAGE_MAX], stamp, readable)),
            (RECENT_PAGE, recent_page(page, recent, stamp, readable))):
        path.parent.mkdir(exist_ok=True)
        path.write_text(html_text, "utf-8")

    (ROOT / "about").mkdir(exist_ok=True)
    (ROOT / "about" / "index.html").write_text(about_page(page, stamp, readable), "utf-8")
    FUTURES_PAGE.parent.mkdir(exist_ok=True)
    FUTURES_PAGE.write_text(futures_page(page, categories, explainers, futures, stamp, readable, more), "utf-8")
    for e in explainers:
        path = FUTURES_PAGE.parent / e["slug"] / "index.html"
        path.parent.mkdir(exist_ok=True)
        path.write_text(explainer_page(page, e, categories, futures, stamp, readable), "utf-8")

    history = update_history(recent, guides, own, shared, live=not args.from_file)
    for g in guides:
        path = ROOT / "rockets" / g["slug"] / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rocket_page(page, g, guides, upcoming, history, now, stamp, readable), "utf-8")

    story_bar = event_html(event, now, limit=2) + "\n" if event_for else ""
    story_pages = write_story_pages(page, paged, event_for, story_bar)
    newest = sorted(paged, key=lambda s: (max(s["added"], s["date"]), s["date"]), reverse=True)
    for folder in FEEDS:
        mine = [s for s in newest if not folder or story_section(s)[0] == folder]
        write_if_changed(ROOT / folder / "feed.xml", feed_xml(folder, mine))
    write_if_changed(ROOT / "news-sitemap.xml", news_sitemap(newest, now))

    DATA_FILE.write_text(json.dumps({"updated": stamp, "source": "The Space Devs Launch Library 2",
                                     "launches": launches, "events": events}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    SITEMAP.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}</loc><lastmod>{stamp[:10]}</lastmod><changefreq>hourly</changefreq></url>\n'
        + "".join(f'  <url><loc>{SITE_URL}{p}/</loc><lastmod>{stamp[:10]}</lastmod><changefreq>hourly</changefreq></url>\n'
                  for p in ["spacex", HUMAN_FOLDER, "deep-space-news", WEBB_FOLDER, "future-of-space", "recent-launches", "about"]
                  + [f"future-of-space/{e['slug']}" for e in explainers]
                  + [f"rockets/{g['slug']}" for g in guides])
        + "".join(f'  <url><loc>{SITE_URL}{p}/</loc><lastmod>{s["date"].strftime("%Y-%m-%d")}</lastmod></url>\n'
                  for p, s in sorted(story_pages, key=lambda x: x[1]["date"], reverse=True)) +
        '</urlset>\n', "utf-8")
    print(f"Wrote {len(launches)} launches at {stamp}")


if __name__ == "__main__":
    main()
