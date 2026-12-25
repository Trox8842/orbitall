#!/usr/bin/env python3
"""Work through article_inbox.json so no article is missed (see ARTICLES.md).

    python3 scripts/article_inbox.py                  # every article still waiting, newest first
    python3 scripts/article_inbox.py --set-aside      # articles the filters left out by themselves
    python3 scripts/article_inbox.py --decide FILE    # record decisions from a JSON list
    python3 scripts/article_inbox.py --check          # check the log; lists anything left over
    python3 scripts/article_inbox.py --report [DAYS]  # coverage summary (default 7 days)

FILE holds a list like:
    [{"url": "https://...", "decision": "link", "topic": "Mars"},
     {"url": "https://...", "decision": "skip", "reason": "opinion"},
     {"url": "https://...", "decision": "skip", "reason": "repeat", "same_as": "https://... (the one kept)"}]
An article from a web search that isn't in the inbox also needs "title", "site" and "published".
Articles used in a news/, futures/ or briefings/ file count as done without a decision.
"""

import json
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_news import TOPICS                      # noqa: E402
from collect_articles import key, parse_date, set_aside       # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
INBOX, LOG = ROOT / "article_inbox.json", ROOT / "article_log.json"
REASONS = {"opinion", "repeat", "no category", "routine", "paywalled", "not news", "wrong or thin"}


def load(path, empty):
    return json.loads(path.read_text("utf-8")) if path.exists() else empty


def all_topics():
    return TOPICS | {c["name"] for c in json.loads((ROOT / "futures_guides.json").read_text("utf-8"))["categories"]}


def used_urls():
    used = set()
    for folder in ("news", "futures", "briefings"):
        for f in (ROOT / folder).glob("*.json"):
            used |= {key(a.get("url")) for a in json.loads(f.read_text("utf-8")).get("articles") or []}
    return used


def problems_in(e, topics):
    out = []
    if not (e.get("url") or "").startswith("https://"):
        out.append("link must start with https://")
    if e.get("decision") == "link":
        if e.get("topic") not in topics:
            out.append(f"topic must be one of: {', '.join(sorted(topics))}")
        if not e.get("title") or not e.get("site") or not parse_date(e.get("published")):
            out.append("needs title, site and published date")
    elif e.get("decision") == "skip":
        if e.get("reason") == "repeat" and not (e.get("same_as") or "").startswith("https://"):
            out.append("a repeat needs same_as: the link of the article that was kept")
        if e.get("reason") not in REASONS:
            out.append(f"reason must be one of: {', '.join(sorted(REASONS))}")
    else:
        out.append('decision must be "link" or "skip"')
    return out


def main():
    args = sys.argv[1:]
    inbox, log = load(INBOX, {"sources": {}, "articles": []}), load(LOG, [])
    topics, used, decided = all_topics(), used_urls(), {key(e["url"]): e for e in log}
    known = {key(a["url"]): a for a in inbox["articles"]}

    if "--decide" in args:
        now, bad = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), []
        entries = json.loads(Path(args[args.index("--decide") + 1]).read_text("utf-8"))
        for d in entries:
            src = known.get(key(d.get("url")), {})
            e = {**{k: src.get(k, "") for k in ("title", "url", "site", "published")}, **d, "decided": now}
            issues = problems_in(e, topics)
            if issues:
                bad.append(f"{d.get('url')}: {'; '.join(issues)}")
            decided[key(e["url"])] = e
        if bad:
            sys.exit("Nothing saved. Fix these first:\n" + "\n".join(bad))
        LOG.write_text("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in decided.values()) + "\n]\n", "utf-8")
        print(f"Saved {len(entries)} decisions.")

    cfg = json.loads((ROOT / "article_sources.json").read_text("utf-8"))
    left_out = {k: set_aside(a, cfg) for k, a in known.items()}
    waiting = [a for k, a in known.items() if k not in used and k not in decided and not left_out[k]]
    if "--set-aside" in args:
        for k, a in known.items():
            if left_out[k] and k not in used and k not in decided:
                print(f"{a['published'][:10]} | {left_out[k]} | {a['site']} | {a['title']}\n    {a['url']}")
        return

    if "--check" in args:
        bad = [f"{e.get('url')}: {p}" for e in log for p in problems_in(e, topics)]
        bad += [f"{e['url']}: logged as opinion but used in a story or briefing"
                for k, e in decided.items() if e.get("reason") == "opinion" and k in used]
        print("\n".join(bad) or f"All {len(log)} logged decisions look good.")
        print(f"{len(waiting)} article(s) still waiting for a decision.")
        sys.exit(1 if bad else 0)

    down = [f"{n} (last worked {s['last_ok'] or 'never'}): {s['error']}" for n, s in inbox["sources"].items() if not s["ok"]]
    if "--report" in args:
        rest = args[args.index("--report") + 1:]
        since = datetime.now(timezone.utc) - timedelta(days=int(rest[0]) if rest else 7)
        recent = {k: a for k, a in known.items() if parse_date(a["published"]) >= since}
        tally = Counter("in a story or briefing" if k in used else
                        "linked" if decided.get(k, {}).get("decision") == "link" else
                        f"left out: {decided[k]['reason']}" if k in decided else
                        f"filtered: {left_out[k]}" if left_out[k] else "WAITING" for k in recent)
        print(f"{len(recent)} articles published since {since:%b %d}")
        for what, n in tally.most_common():
            print(f"  {n:4}  {what}")
        print("Sources not working: " + ("; ".join(down) or "none"))
        return

    if "--decide" in args:
        print(f"{len(waiting)} article(s) still waiting.")
        return
    print(f"{len(waiting)} waiting (checked {inbox.get('checked', 'never')})")
    for a in waiting:
        note = f" [{a['flag'].upper()}]" if a["flag"] else ""
        print(f"{a['published'][:10]} | {a['topic_hint'] or 'no topic found'} | {a['site']} | {a['title']}{note}\n    {a['url']}")
    if down:
        print("SOURCES NOT WORKING:\n  " + "\n  ".join(down))


if __name__ == "__main__":
    main()
