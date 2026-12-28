# orbitall
Simple free aggregator of public space launch data.

## How the page stays up to date
- `scripts/build.py` fetches upcoming launches from [The Space Devs Launch Library 2](https://thespacedevs.com/llapi)
  and writes them straight into `index.html` (between the `BUILD:` comments), plus `launches.json` and `sitemap.xml`.
- `.github/workflows/update-launches.yml` runs it every 3 hours and commits the result.
  To update right away: **Actions → Update launches → Run workflow**.
- Because the launches are in the HTML itself, search engines can read them, and visitors never hit the API's rate limit.

Edit the page design in `index.html` as usual, but leave the `<!-- BUILD:... -->` comments in place.
Test locally with `python scripts/build.py` (no packages needed).

## Deep space news
- Stories about the Moon, Mars, the planets and beyond live in `news/*.json`, one file per story. Stories with the
  topic `Human spaceflight` get their own page, `human-spaceflight/`.
  `scripts/build.py` shows the newest 12 from the last 30 days in the **Deep space news** section.
- The research procedure is in `NEWS.md`; check files with `python3 scripts/check_news.py`.

## Extra pages
- `scripts/build.py` also writes `spacex/`, `deep-space-news/` and `recent-launches/` (each an `index.html`)
  from the finished home page, each with its own title and description. The home page previews the 3 newest
  stories and results with "See all" links.
- The SpaceX page, `spacex/index.html`, is about news and innovation: SpaceX stories from `news/` and
  `futures/`, what SpaceX is building (`SPACEX_PROJECTS` in `scripts/build.py`), then only its next launch.
- `future-of-space/` and its explainer pages come from `futures/*.json` and `futures_guides.json` (see `FUTURES.md`).

## Rocket pages
- `scripts/build.py` also writes `rockets/<rocket>/` for every rocket in `rocket_guides.json` (Falcon 9, Starship,
  Electron, Ariane 6, Long March). To add a rocket, add an entry there: `match` is the text to look for in the
  rocket's name, and the rest is the guide, facts, questions and sources shown on its page.
- `rocket_history.json` remembers each finished launch of those rockets, so their results never drop off. Don't edit it by hand.
- Each rocket page opens with the next launch, above the newsletter box. An optional `spotlight` in
  `rocket_guides.json` adds the latest result and "What's next" (see "Landing times" in `BRIEFINGS.md`).

## James Webb news
- `deep-space-news/james-webb/` lists every story in `news/` from the last year that mentions Webb. Nothing extra to fill in.

## Visitor counter
- Cloudflare Web Analytics: one script line just before `</body>` in `index.html`. `scripts/build.py` copies it to every
  other page. Keep the privacy sentence in the About note in step with it.
- Google Analytics (added Dec 27, 2026, ID G-K107FGLV17): the block just above the Cloudflare line in `index.html`, copied
  the same way. Runs only on orbitallspace.com, skips browsers that report they are automated, never sets ad cookies, and
  sets no analytics cookies in the EU/EEA, the UK or Switzerland. Edit it in `index.html` only.
- Opening `https://orbitallspace.com/?count=off` once in a browser stops Google Analytics counting it (the owner's own
  visits); `?count=on` starts again. Cloudflare still counts it.
- **Claude's own visits must not be counted** (owner's rule, Dec 28, 2026). Before looking at the live site in any browser
  (built-in, cloud or Chrome), open `https://orbitallspace.com/?count=off` first and check the "Done" note. A browser that
  starts fresh each time needs it every session. WebFetch is fine: it doesn't run the counter. Open as few live pages as
  the check needs, because Cloudflare still counts them. Never put this link in a post, story or newsletter.
