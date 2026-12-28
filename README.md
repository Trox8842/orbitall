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

## Story pages
- Every story in `news/` and `futures/` from the last 90 days gets its own page at `<section>/<file name>/`
  (`STORY_DAYS` in `scripts/build.py`), listed in `sitemap.xml`. Headlines on the section pages open it.
- After 90 days the build deletes the page; `404.html` sends old links to the section page, so the site doesn't grow without end.
- Each story page has its own preview image (`preview.jpg`, 1200x630) for shared links, drawn by `scripts/story_image.py`
  with Pillow (installed by the GitHub Action) and the Inter font in `scripts/fonts` (SIL Open Font License).

## Story photos
- A story file may have a `photo` (see `PHOTOS.md`). The GitHub Action downloads it as `photo.jpg` in the story's folder
  and shows it on the story page, its card and behind the headline in the shared-link picture.
  `python3 scripts/photo_list.py` lists stories without one. The contact email on the About page comes from the
  repository variable `ORBITALL_CONTACT_EMAIL` (Settings > Secrets and variables > Actions > Variables).

## Feeds, Google News and About
- RSS feeds of the newest 50 stories: `feed.xml` (everything) and `<section>/feed.xml`, linked from every page's head and footer.
- `news-sitemap.xml` lists story pages published in the last 2 days, the Google News format; `robots.txt` points to it.
- Story pages show "By OrbitAll", the date OrbitAll published the story and, if different, the date of the news. `about/` says
  who publishes OrbitAll, how stories are made, the rules and how to report a mistake (`ABOUT_SECTIONS` in `scripts/build.py`).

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
- Cloudflare Web Analytics: one small script just before `</body>` in `index.html`. `scripts/build.py` copies it to every
  other page. Keep the privacy sentence in the About note in step with it.
- Google Analytics (added Dec 27, 2026, ID G-K107FGLV17): the block just above the Cloudflare line in `index.html`, copied
  the same way. Runs only on orbitallspace.com, skips browsers that report they are automated, never sets ad cookies, and
  sets no analytics cookies in the EU/EEA, the UK or Switzerland. Edit it in `index.html` only.
- Opening `https://orbitallspace.com/?count=off` once in a browser stops Google Analytics and Cloudflare counting it
  (the owner's own visits); `?count=on` starts again.
- **Claude's own visits must not be counted** (owner's rule, Dec 28, 2026). Before looking at the live site in any browser
  (built-in, cloud or Chrome), open `https://orbitallspace.com/?count=off` first and check the "Done" note. A browser that
  starts fresh each time needs it every session. WebFetch is fine: it doesn't run the counter. Never put this link in a post, story or newsletter.
