#!/usr/bin/env python3
"""Collect every new space article into article_inbox.json (see ARTICLES.md).

Runs hourly in the "Update launches" GitHub Action. It only gathers: nothing here goes on the
site until a news run has read the article and made a decision in article_log.json.

Usage: python3 scripts/collect_articles.py
"""

import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "article_inbox.json"
SOURCES = ROOT / "article_sources.json"
API = "https://api.spaceflightnewsapi.net/v4/articles/"
AGENT = "OrbitAll/1.0 (+https://github.com/Trox8842/orbitall)"
MAX_PAGES = 15                    # 100 articles a page


def key(url):
    """The same article shared with tracking tags, www. or a final slash counts once."""
    p = urlsplit((url or "").strip())
    query = [(k, v) for k, v in parse_qsl(p.query) if not re.match(r"utm_|fbclid|gclid|ref$", k)]
    return urlunsplit(("https", p.netloc.lower().removeprefix("www."), p.path.rstrip("/"), urlencode(query), ""))


def clean(text):
    text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    return " ".join(html.unescape(text).split())


def title_key(title):
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def parse_date(text):
    text = (text or "").strip()
    for reader in (parsedate_to_datetime, lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))):
        try:
            dt = reader(text)
            return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
        except Exception:
            pass
    return None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read(20_000_000)


def from_api(since):
    url = API + "?" + urlencode({"limit": 100, "ordering": "-published_at", "published_at_gte": since.strftime("%Y-%m-%dT%H:%M:%SZ")})
    out = []
    for _ in range(MAX_PAGES):
        page = json.loads(fetch(url))
        for a in page["results"]:
            out.append({"title": clean(a.get("title")), "url": a.get("url") or "", "site": a.get("news_site") or "",
                        "published": a.get("published_at"), "about": clean(a.get("summary")), "categories": []})
        url = page.get("next")
        if not url:
            return out
    raise RuntimeError(f"more than {MAX_PAGES * 100} articles; raise MAX_PAGES")


def local(tag):
    return tag.rsplit("}", 1)[-1].lower()


def from_feed(name, data):
    """RSS 2.0, RSS 1.0 or Atom."""
    if b"<!ENTITY" in data[:5000]:
        raise ValueError("feed declares XML entities")
    out = []
    for item in ET.fromstring(data).iter():
        if local(item.tag) not in ("item", "entry"):
            continue
        a = {"title": "", "url": "", "site": name, "published": "", "about": "", "categories": []}
        for c in item:
            tag, text = local(c.tag), c.text or ""
            if tag == "title" and not a["title"]:
                a["title"] = clean(text)
            elif tag == "link" and not a["url"]:
                a["url"] = (text or c.get("href") or "").strip()
            elif tag in ("pubdate", "published", "date", "updated") and not a["published"]:
                a["published"] = text
            elif tag in ("description", "summary") and not a["about"]:
                a["about"] = clean(text)
            elif tag == "category":
                a["categories"].append(clean(text or c.get("term")))
        out.append(a)
    if not out:
        raise ValueError("no articles in the feed")
    return out


def matches(patterns, text):
    return any(re.search(p, text, re.I) for p in patterns)


def set_aside(a, cfg):
    """Why an article is never pertinent (photo pages, live pages...), or "". A pattern reads the headline
    unless it starts with url: or about:"""
    for why, pats in cfg["set_aside"].items():
        for p in pats:
            where, _, rest = p.partition(":") if p.startswith(("url:", "about:")) else ("title", "", p)
            if re.search(rest, a.get(where) or "", re.I):
                return why
    return ""


def label(a, cfg):
    """Suggest a topic, and flag what looks like opinion. Hints only: a news run decides."""
    op = cfg["opinion"]
    flag = ""
    if (matches(op["title"], a["title"]) or matches(op["url"], a["url"])
            or any(matches(op["category"], c) for c in a["categories"])):
        flag = "looks like opinion"
    else:
        flag = set_aside(a, cfg)
    topic = next((t for t, pats in cfg["topics"] if matches(pats, a["title"])), "")
    topic = topic or next((t for t, pats in cfg["topics"] if matches(pats, a["about"])), "")
    return topic, flag


def main():
    cfg = json.loads(SOURCES.read_text("utf-8"))
    old = json.loads(INBOX.read_text("utf-8")) if INBOX.exists() else {"sources": {}, "articles": []}
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    since, keep = now - timedelta(days=cfg["lookback_days"]), now - timedelta(days=cfg["keep_days"])
    items = {key(a["url"]): a for a in old["articles"] if (parse_date(a["published"]) or now) >= keep}
    titles = {title_key(a["title"]) for a in items.values()}
    status, new = {}, 0

    jobs = [("Spaceflight News API", lambda: from_api(since))]
    jobs += [(f["name"], lambda f=f: [a for a in from_feed(f["name"], fetch(f["url"]))
                                  if re.search(f.get("only", ""), a["title"] + " " + a["about"], re.I)]) for f in cfg["feeds"]]
    for name, get in jobs:
        try:
            found = get()
        except Exception as err:
            before = old["sources"].get(name) or {}
            status[name] = {"ok": False, "last_ok": before.get("last_ok", ""), "error": str(err)[:160]}
            print(f"{name}: failed ({err})")
            continue
        status[name] = {"ok": True, "last_ok": stamp, "error": ""}
        for a in found:
            dt, k = parse_date(a["published"]), key(a["url"])
            if not a["title"] or not a["url"].startswith("https://") or not dt or dt < since or k in items:
                continue
            if title_key(a["title"]) in titles:      # the same release carried by a second feed
                continue
            topic, flag = label(a, cfg)
            items[k] = {"title": a["title"], "url": a["url"], "site": a["site"],
                        "published": dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "about": a["about"][:240],
                        "topic_hint": topic, "flag": flag, "found": stamp}
            titles.add(title_key(a["title"]))
            new += 1
    rows = sorted(items.values(), key=lambda a: a["published"], reverse=True)
    INBOX.write_text(json.dumps({"checked": stamp, "sources": status, "articles": rows},
                                ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{new} new articles, {len(rows)} in the inbox, {sum(s['ok'] for s in status.values())} of {len(status)} sources worked")
    if not any(s["ok"] for s in status.values()):
        sys.exit("No source could be read.")


if __name__ == "__main__":
    main()
