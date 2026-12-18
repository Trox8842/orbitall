#!/usr/bin/env python3
"""List launches that need a mission briefing, soonest first (see BRIEFINGS.md).

A launch is in the queue when liftoff is within 14 days (before or after) and:
  - it has no briefing file yet, or
  - its briefing is more than 3 days old, or
  - it has flown since its briefing was written (time for after-launch coverage).
Routine Starlink batches covered by a shared note are skipped.
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WINDOW = timedelta(days=14)
STALE = timedelta(days=3)
MAX_PER_RUN = 10


def parse(iso):
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except Exception:
        return None


def shared_notes():
    notes = []
    for f in (ROOT / "briefings" / "shared").glob("*.json"):
        notes.append(json.loads(f.read_text("utf-8")))
    return notes


def covered_by_shared(launch, notes):
    for s in notes:
        names = [x.lower() for x in s.get("name_contains", [])]
        rockets = [x.lower() for x in s.get("rocket_contains", [])]
        if (any(x in launch["name"].lower() for x in names)
                and (not rockets or any(x in launch["rocket"].lower() for x in rockets))):
            return True
    return False


def main():
    now = datetime.now(timezone.utc)
    launches = json.loads((ROOT / "launches.json").read_text("utf-8"))["launches"]
    notes = shared_notes()
    queue = []
    for l in launches:
        net = parse(l.get("net") or "")
        if not net or abs(net - now) > WINDOW or covered_by_shared(l, notes):
            continue
        f = ROOT / "briefings" / f"{l['id']}.json"
        reason = None
        if not f.exists():
            reason = "no briefing yet"
        else:
            updated = parse(json.loads(f.read_text("utf-8")).get("updated") or "")
            if not updated or now - updated > STALE:
                reason = "briefing older than 3 days"
            elif net < now and updated < net:
                reason = "launched since the briefing (add after-launch coverage)"
        if reason:
            queue.append((abs(net - now), l, reason))
    queue.sort(key=lambda x: x[0])
    if not queue:
        print("Nothing to research today.")
        return
    for _, l, reason in queue[:MAX_PER_RUN]:
        when = "flew" if parse(l["net"]) < now else "launches"
        flag = " [CLASSIFIED]" if l.get("classified") else ""
        print(f"{l['id']} | {l['name']}{flag} | {when} {l['net']} | {reason}")
    if len(queue) > MAX_PER_RUN:
        print(f"... and {len(queue) - MAX_PER_RUN} more for later runs")


if __name__ == "__main__":
    main()
