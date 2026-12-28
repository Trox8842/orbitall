# Future of Space: research procedure

Future of Space (`future-of-space/`) covers space projects that are still ahead of us and will change
life on Earth. Each story lives in `futures/<date>-<short-slug>.json`. The categories and the
explainer pages live in `futures_guides.json`.

**Read `ARTICLES.md` first.** It has the no-opinion rule and the article inbox, which makes sure nothing is
missed.

## The five categories (use the names exactly)

| Category | Covers | Leaves out |
|---|---|---|
| `Data centers in space` | Orbital computing: Starmind, Project Suncatcher, Kyber Galaxy, Europe's plans; cost, cooling, doubts | Share prices |
| `Communications from space` | Phone service, internet, emergency links, navigation, laser links, Moon networks | Routine Starlink launches, phone or plan shopping advice |
| `Space defense` | Golden Dome, military satellites, budgets, treaties, other countries' programs | How any weapon works |
| `Moon Base and the lunar economy` | Plans, contracts, budgets, power, mining, rules for the Moon | Landings, launches and discoveries (Deep space news has them) |
| `Space junk and crowded orbits` | Debris, reentries, collision risk, clean-up missions, rules | |

Military communications go under `Space defense`. If a Moon story fits both sections, Deep space
news gets it.

## Each run

1. `git pull`, then `python3 scripts/check_futures.py --recent`. Never repeat a story.
2. Go through the whole article inbox and search every category for what it missed, as `ARTICLES.md` says.
   Write a story for every real development, with no limit per run or category, but cover each subject once
   ("One subject, one entry" in `ARTICLES.md`). Other relevant, factual
   articles become links under "More articles". A quiet week can have few.
3. Choose the best 1 to 3 ("Choosing the best 1 to 3" in `ARTICLES.md`) and open the `https://` articles per story with WebFetch, best first. Prefer agencies, regulators,
   companies' own announcements and established outlets. Skip a story if sources are thin or disagree.
   Never use opinion pieces or a campaign group's own press release.
4. Write a `headline` (our own words, at most 90 characters, saying what happened; the story's own page uses it for 90
   days), then two short texts in your own words:
   - `summary` (at most 280 characters): what happened, with the date or number that matters. Say
     "plans", "aims" or "expects" for anything that hasn't happened.
   - `why` (at most 200 characters; the site shows it as "**THE BIG PICTURE:**", so don't type the label): what it could change for people on Earth. Say "could" unless a
     source states it.
5. `Space defense` rules: say who claims what, include the other side or the critics, take no
   position, and never describe how a weapon works.
6. Save the file, then run `python3 scripts/check_futures.py` and fix everything it reports:

   ```json
   {
     "date": "2026-12-21T12:00:00Z",
     "category": "Communications from space",
     "project": "AST SpaceMobile",
     "headline": "AT&T, T-Mobile and Verizon pick AST SpaceMobile for phone service from space",
     "summary": "...",
     "why": "...",
     "articles": [{"title": "Headline as published", "url": "https://...", "site": "Light Reading",
                   "published": "2026-12-21T12:00:00Z"}],
     "added": "2026-12-22T14:00:00Z"
   }
   ```

7. Run `python3 scripts/article_inbox.py --check`, then commit only the `futures/` files, any `news/` files and
   `article_log.json` (message like `Futures: AST SpaceMobile, Moon Base`) and push to
   `main`. The "Update launches" GitHub Action rebuilds the site.

## On the site

The page shows stories from the last 90 days, newest first in each category. The home page shows the
single newest one. Check the explainers in `futures_guides.json` once a month: dates, prices and
numbers change.
