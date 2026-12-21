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
- Stories about the Moon, Mars, the planets and beyond live in `news/*.json`, one file per story.
  `scripts/build.py` shows the newest 12 from the last 30 days in the **Deep space news** section.
- The research procedure is in `NEWS.md`; check files with `python3 scripts/check_news.py`.

## Extra pages
- `scripts/build.py` also writes `spacex/`, `deep-space-news/` and `recent-launches/` (each an `index.html`)
  from the finished home page, each with its own title and description. The home page previews the 3 newest
  stories and results with "See all" links.
- The SpaceX page, `spacex/index.html`, from the finished home page, keeping only SpaceX launches,
  with its own title, description and a Starship summary. Edit the home page design and both pages follow.
