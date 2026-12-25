# Articles: how OrbitAll catches everything

The goal is to give readers **every relevant article** in OrbitAll's categories. This page is the shared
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

## How an article gets from the web to the site

1. **Collected every hour.** `scripts/collect_articles.py` reads the Spaceflight News API (NASA,
   SpaceNews, Spaceflight Now, NASASpaceflight, Ars Technica, ESA, European Spaceflight and others) and
   the feeds in `article_sources.json`, and puts every new article in `article_inbox.json`. The topic and
   opinion flags are only hints.
2. **Decided by a news run.** Every article ends up in one of three places:
   - **Story:** its own summary in `news/` or `futures/`, for any real development: a discovery,
     milestone, result, decision, problem or fix. There is no limit per run or per topic. Reports of the
     same development go in one story, up to 8 articles, clearest first.
   - **Link:** relevant and factual, but not a new development of its own (background, a mission blog, a
     smaller study). It appears under "More articles" on its topic's page for 30 days.
   - **Skip**, with a reason: `opinion`, `duplicate` (same facts as an article already linked), `no category`,
     `routine`, `paywalled`, `not news`, `wrong or thin`.
3. **Published** when the run pushes to `main`.

## Each deep space or Future of Space run

Both runs clear the **whole** inbox, for all sections: Deep space news, Human spaceflight (added Dec 25, 2026 at
the owner's request) and Future of Space. `NEWS.md` and `FUTURES.md` say what each topic covers.

1. `git pull`, then `python3 scripts/article_inbox.py` lists every article still waiting.
2. Open each article you will use as a story or a link with WebFetch: it must load, match its headline, be
   free to read and pass the no-opinion rule. Articles that are plainly `routine`, `not news`, `duplicate` or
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

## Mission briefings

The site links up to 10 launch-tagged news articles by itself, and a briefing can add up to 8 more. Link every good article
that is about that launch. If an automatic article on a launch turns out to be opinion, record it as
`skip` / `opinion` with `--decide` (include its title, site and date): that removes it from the whole site.

## Adding a source

Add a line to `feeds` in `article_sources.json`. Use outlets that report news, are free to read and allow
automatic reading of their feed.
