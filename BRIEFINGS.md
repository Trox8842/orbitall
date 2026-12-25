# Mission briefings: daily research procedure

This is the procedure the daily "OrbitAll mission briefings" scheduled task follows.
It adds a plain-English **Why it matters** note and a few **Impact** articles to each
launch's Mission Briefing on the site. Space-news articles from the Spaceflight News API
are added automatically by `scripts/build.py`; this procedure only covers the research
that needs a person (or Claude) to search the web.

## Rules set by the owner

- **No opinion.** Every link must be factual reporting. The full rule is in `ARTICLES.md`.
- **Window:** research launches from **14 days before liftoff to 14 days after**.
  After liftoff, look for coverage of how it went and what happened next.
- **Classified missions stay listed.** The site labels them "Classified mission"
  automatically. For these, only describe what is publicly known (who it is for and the
  general purpose). Never speculate about secret capabilities.
- **Routine Starlink batches on Falcon 9** use the shared note in
  `briefings/shared/starlink.json`. Do not research them one by one.
  Starship flights are not routine and get their own briefing.

## Each run

1. Get the latest repo (`git pull`) and list what needs research:

   ```
   python3 scripts/briefing_queue.py
   ```

   It prints up to 10 launches, soonest first, that have no briefing yet, have a briefing
   older than 3 days, or have flown since their briefing was written.

2. For each launch in the queue:
   - Search the web (2–4 searches) for **why the mission matters to people on Earth**:
     the satellite's purpose, who uses its data or service, and what it improves
     (weather forecasts, internet access, navigation, climate monitoring, science,
     disaster response…). After liftoff, also search for how the launch went.
   - Pick the **best 1–3 articles** as "Choosing the best 1 to 3" in `ARTICLES.md` explains, best first. Good sources: space agencies (NASA, ESA, JAXA,
     ISRO, CNSA), the satellite operator, universities, national weather services,
     major news outlets, established space news sites. Prefer articles published within
     14 days of liftoff; an older article is fine if it is the best explanation of the
     mission's purpose.
   - Only use `https://` links. Open each link (WebFetch) to confirm it loads, is about
     this mission, is not behind a paywall and is not opinion. Also look over the automatic articles
     this launch already has (`news` in `launches.json`) and remove any opinion piece as
     `ARTICLES.md` explains.
   - Mark an article `"angle": "impact"` if it is mainly about benefits to people or
     the planet, otherwise `"angle": "coverage"`.
   - Write **Why it matters**: 1–2 sentences, at most 300 characters, plain English for a
     curious beginner, factual and neutral, no hype. Base it only on what the sources say,
     in your own words; never copy sentences from an article.
   - If nothing reliable is found, skip the launch this run (do not invent anything).

3. Save one file per launch at `briefings/<launch id>.json`:

   ```json
   {
     "launch_id": "22e117bf-041c-49d5-9d09-7b180036e143",
     "launch_name": "Ariane 62 | Metop-SG B1",
     "why_it_matters": "One or two plain-English sentences.",
     "classified": false,
     "articles": [
       {"title": "Headline as published", "url": "https://...", "site": "ESA",
        "published": "2026-12-10T09:00:00Z", "angle": "impact"}
     ],
     "updated": "2026-12-18T14:00:00Z"
   }
   ```

   The launch ID and name come from `launches.json`. Set `published` to the article's
   date if known (ISO format), otherwise `""`. Set `updated` to the current UTC time.

4. Check before publishing:

   ```
   python3 scripts/check_briefings.py
   ```

   Fix anything the checker reports. Then commit **only the `briefings/` files** (and `article_log.json` if you changed it), with a
   message like `Briefings: Metop-SG B1, IRIDE 1`, and push to `main`. Do not run
   `scripts/build.py` (it needs network access the task may not have) and do not commit
   `index.html` or `launches.json`: pushing briefings starts the "Update launches"
   GitHub Action, which rebuilds the site within a minute or two. If the push is rejected
   because the hourly update pushed first, `git pull --rebase` and push again.

5. End with a short summary: which launches got briefings, and any that were skipped.

## Landing times (Starship and other notable landings)

People search for "when does Starship land", so every Starship briefing needs a `landing` list.
**Before launch**, use the planned times SpaceX publishes in its mission timeline, as minutes after
liftoff. The page works out the clock time, moves it if the launch slips, and shows nothing until the
liftoff time is exact:

```json
"landing": [
  {"part": "Booster", "plan": "tower catch", "minutes_after_liftoff": 6.5},
  {"part": "Ship", "plan": "tower catch", "minutes_after_liftoff": 1352}
]
```

**After each landing**, the same day, replace the plan with what happened (`time` is optional, in UTC):

```json
{"part": "Ship", "result": "caught at the launch tower", "time": "2026-12-22T19:46:00Z"}
```

Never guess a time or a result. If none is published, leave `landing` out. Also rewrite
`why_it_matters` in the past tense once the flight is over.

The Starship page's title, latest result and "What's next" come from `spotlight` in
`rocket_guides.json`. It belongs to one launch (`launch_id`) and disappears when a newer Starship flight
has a result, so write a new one after each flight, with sources.

## Shared notes

`briefings/shared/*.json` hold one note reused by many launches:

```json
{"name_contains": ["Starlink Group"], "rocket_contains": ["Falcon 9"], "why_it_matters": "..."}
```

A launch uses a shared note only when it has no briefing file of its own.
