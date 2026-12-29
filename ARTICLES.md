# Articles: how OrbitAll catches everything

**Primary goal (owner, Dec 26, 2026): more views and newsletter subscribers from our content.** Be timely, clear and worth
sharing, and give readers a next step. Never trade facts for clicks. Details: `MANAGER.md`.

The goal is to give readers **every pertinent subject** in OrbitAll's categories, **without repeats** (owner's
decision, Dec 25, 2026). OrbitAll reads through everything so its readers don't have to: their time is
valuable, and nobody needs hundreds of articles on a topic when 10 will do. This page is the shared
rulebook for the deep space, SpaceX, Future of Space and mission briefing runs. Where another
document sets a smaller limit, this one wins.

## The no-opinion rule (owner's rule, applies to every link on the site)

OrbitAll links **reporting and facts**, and readers form their own opinions. Never link:

- opinion pieces, op-eds, editorials, commentary, columns, letters, guest essays or reviews;
- articles that argue what should happen, or predict winners and losers, in the writer's own voice;
- petitions, campaign pages, or a group's press release arguing its side (link a news report of it instead);
- sponsored posts, shopping pages, fan-site rumors.

A news report that quotes people who disagree is fine: the test is whether **the article itself** argues a
side. A headline can hide this, so open the article. If you can't tell, leave it out.

## Never talk down to readers (owner's rule, Dec 28, 2026)

Write clearly, but never *tell* readers it is simple. No "plain English", "plain language", "explained simply",
"in simple terms", "for beginners" or the like, anywhere a reader can see it: page titles, meta descriptions,
subtitles, summaries, The Big Picture, briefings, posts (X, Bluesky and Facebook), profile bios or the newsletter. The
owner finds it condescending. `scripts/health_check.py` flags it on the site, and `scripts/social_queue.py --count` in posts.

## One subject, one entry

A subject is one event, discovery, decision or mission step, not a whole mission. "Starship's first double catch"
is one subject however many outlets report it; "Starship refuels in orbit" would be another.

- Cover each subject once. Pick the clearest factual report, usually the agency, the mission team or the
  outlet with the most detail. A story can carry up to 3 articles, but only if each adds facts the others lack.
- Everything else on that subject is skipped as `repeat`, with `same_as` set to the article that was kept.
- **Exception: a breakthrough or real change.** A subject already on the site gets a new story when something
  changed that readers should know: a technological first, a new result or measurement, a failure or its
  cause, a decision, or an outcome that settles an open question. Say in the summary what is new. New photos, new
  quotes, a preview, an anniversary or another outlet's version is not a change.
- When a second article only updates a story from the last 7 days (a second spacewalk finishes the repair),
  update that story's file instead of adding one.
- Two studies on the same object are separate subjects only if their findings differ.

## One release, more than one story

Before leaving an agency or company release, read it to the end and ask: does it also hold a **second development**, such as
a new launch or landing date, a delay, a cancellation, a failure or a test result? (Owner's request, Dec 28, 2026: NASA's
Dec. 21 contract release also said Griffin-1 was now aimed at early 2027, and the site missed it.) If so, and the site
doesn't have it yet, give it its own story. The same release may be linked in both. Compare a new date with the last one the site or a source
gave, and check when the change first came out, so that old news is never presented as new.

## Choosing the best 1 to 3

A big discovery can have dozens of articles. The reader should get the 1 to 3 that explain it fully, so
that nobody needs to open the rest. Compare at least 5 candidates when that many exist (inbox plus a search),
then fill these three jobs, each with the single best article:

1. **The discovery (always).** What was found, by whom, how, and how sure they are. Prefer the source: the space
   agency, mission team, university or journal, if it is readable for a beginner. Otherwise the most complete report.
2. **The long-term impact.** What it could change: future missions, science, or life on Earth. The impact must be
   stated by the scientists, the agency or a named expert in a factual report. A writer's own prediction is opinion.
3. **The independent check.** Outside experts, limits, doubts, or how it fits earlier findings.

- **Stop as soon as the jobs are done.** If one article does all three, link only that one.
- **Remove-one test:** if dropping an article would lose the reader nothing, drop it.
- Prefer the original over rewrites of it, the article with numbers and named sources over a short one, and the latest
  version when facts have changed. Never fill a job with a weak article; leave it empty.
- The summary says what was found and, when a source states it, the possible long-term impact ("could", "NASA says").
- Example, "Frozen water found on the Moon": (1) the agency or journal release on the find; (2) a report where mission
  planners explain what it means for drinking water, air and fuel at a Moon base; (3) a report where outside scientists
  say how much there may be and what is still unknown. Every other version is a `repeat`.

## How an article gets from the web to the site

1. **Collected every hour.** `scripts/collect_articles.py` reads the Spaceflight News API (NASA,
   SpaceNews, Spaceflight Now, NASASpaceflight, Ars Technica, ESA, European Spaceflight and others) and
   the feeds in `article_sources.json`, and puts every new article in `article_inbox.json`. The topic and
   opinion flags are only hints. Photo pages, live pages, launch previews, rover logs, podcasts and sponsored
   posts are filtered out by the `set_aside` rules in `article_sources.json`. Once a month, look over
   `python3 scripts/article_inbox.py --set-aside` for anything filtered by mistake.
2. **Decided by a news run.** Every article ends up in one of three places:
   - **Story:** its own summary in `news/` or `futures/`, for any real development: a discovery,
     milestone, result, decision, problem or fix. There is no limit per run or per topic. Reports of the
     same development go in one story, up to 3 articles, clearest first.
   - **Link:** relevant and factual, but not a new development of its own (background, a mission blog, a
     smaller study). It appears under "More articles" on its topic's page for 30 days, at most 10 per topic
     (the newest show). Choose the ones worth a reader's time: if a topic already has 10 good links from the
     last 30 days, add one only if it is stronger, and skip the rest as `routine`.
   - **Skip**, with a reason: `opinion`, `repeat` (same subject as an article already kept), `no category`,
     `routine`, `paywalled`, `not news`, `wrong or thin`.
3. **Published** when the run pushes to `main`.

## Each deep space or Future of Space run

Both runs clear the **whole** inbox, for all sections: Deep space news, Human spaceflight (added Dec 25, 2026 at
the owner's request) and Future of Space. `NEWS.md` and `FUTURES.md` say what each topic covers.

1. `git pull`, then `python3 scripts/article_inbox.py` lists every article still waiting.
2. Open each article you will use as a story or a link with WebFetch: it must load, match its headline, be
   free to read and pass the no-opinion rule. Articles that are plainly `routine`, `not news`, `repeat` or
   `no category` from the headline can be skipped unopened.
3. **Search for what the feeds miss**, one WebSearch or more for each topic in `NEWS.md` and each category in
   `FUTURES.md`. Always include China, India, Japan and Europe, and big news outlets (Reuters, AP, BBC),
   which the feeds cover thinly. SpaceNews, Sky & Telescope and NASA JPL don't allow their own
   feeds to be read automatically, so search for their recent stories too.
4. Write the story files, then record the rest in a JSON file outside the repo and save it:

   ```
   python3 scripts/article_inbox.py --decide /tmp/decisions.json
   ```

   The top of `scripts/article_inbox.py` shows the format. Articles in a story need no decision.
5. Check: `python3 scripts/check_news.py`, `python3 scripts/check_futures.py` and
   `python3 scripts/article_inbox.py --check`. Aim for 0 waiting. If a run can't finish, do the newest first;
   the rest stay in the inbox for the next run. Never mark an article skipped just to empty the list.
6. Commit only `news/`, `futures/` and `article_log.json`, and push.
7. Run `python3 scripts/article_inbox.py --report` and put the result in the message to the owner: articles
   published this week, how many were used, how many left out and why, how many are waiting, and any source
   that has stopped working. If `no category` holds something big, name it.

## The morning run (daily, starts 8:33 AM Eastern, ready about 9:00)

Owner's request, Dec 28, 2026: OrbitAll should be known for news while it is current. The four afternoon runs clear the inbox;
this short run publishes the biggest new stories **before the noon posts are written**.

1. `git pull`, then `python3 scripts/article_inbox.py`. Read the headlines from the last 48 hours only (72 on Mondays).
2. Search for what the feeds miss: one search for the day's biggest space news, one beyond the US, and one or two for the
   **Moon lander companies by name**: Voyager Technologies (Astrobotic; Griffin, Peregrine), Intuitive Machines, Firefly
   (Blue Ghost), Blue Origin (Blue Moon) and ispace. Their own news feeds are missing or empty.
3. Publish only real developments from the last 48 hours (72 on Mondays), biggest first, in `news/` or `futures/`, by all the rules on this page.
   Usually 0 to 5 stories. If nothing is big enough, publish nothing.
4. Record decisions only for the articles used and their plain repeats. Leave the rest waiting for the afternoon run.
5. At most 30 web searches and page fetches in total.

## Mission briefings

A launch shows 3 articles at most: the briefing's own first, then launch-tagged news if there is room. If an automatic article on a launch turns out to be opinion, record it as
`skip` / `opinion` with `--decide` (include its title, site and date): that removes it from the whole site.

## Adding a source

Add a line to `feeds` in `article_sources.json`. Use outlets that report news, are free to read and allow
automatic reading of their feed.
