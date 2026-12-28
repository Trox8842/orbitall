# Deep space news: research procedure

This is the procedure the "OrbitAll deep space news" skill follows. It adds a few short,
sourced stories about exploration **beyond Earth orbit** to the **Deep space news** section
of the home page, so OrbitAll covers more than the launch schedule.

**Read `ARTICLES.md` first.** It has the no-opinion rule and the article inbox, which makes sure nothing is
missed.

## What counts as deep space news

| Topic (use exactly) | Examples |
|---|---|
| `Moon` | Artemis, Chang'e, Chandrayaan, SLIM, commercial landers, lunar science |
| `Mars` | Perseverance, Curiosity, Tianwen, Mars orbiters, sample return, Mars missions |
| `Planets` | Jupiter, Saturn, Venus, Mercury, Uranus, Neptune and their moons (Europa Clipper, Juice, BepiColombo…) |
| `Asteroids & comets` | Psyche, Hera, OSIRIS-APEX, Lucy, interstellar comets, planetary defense |
| `Sun` | Parker Solar Probe, Solar Orbiter, Aditya-L1, space weather and solar storms |
| `Telescopes` | JWST, Hubble, Roman, Euclid, Chandra, Rubin and similar discoveries |
| `Exoplanets` | Planets around other stars, atmospheres, habitability findings |
| `Deep space` | Voyager, New Horizons, interstellar space, deep-space networks, anything else beyond the Moon |
| `SpaceX` | Starship test flights and milestones, SpaceX's Moon lander for NASA's Artemis, Falcon Heavy deep-space launches, Mars plans, major firsts (e.g. booster reuse records) |
| `Human spaceflight` | Astronauts and crews, spacewalks, the International Space Station, China's Tiangong, commercial stations (Axiom, Starlab, Haven), crew ships (Dragon, Starliner, Soyuz, Shenzhou, Gaganyaan, Europe's plans), space health |

**`Human spaceflight`** has its own page (`human-spaceflight/`) and a card on the home page; it stays off the Deep
space news page. It is the other exception to the Earth-orbit rule. Moon crews (Artemis) stay under `Moon`, and
Starship under `SpaceX`. Use it for crew launches and landings once they have flown, spacewalks, station problems and fixes,
new stations, astronaut milestones and government decisions. Routine station items (photo posts, media
invitations, TV coverage notices, daily experiment logs) are still skipped as `routine`.

**Leave out:** launch schedules (the launch list covers them), routine Starlink batches and other
Earth-orbit satellites, routine ISS news, company finance, opinion pieces, and Elon Musk's
personal or political news. `SpaceX` stories are the exception to the Earth-orbit rule: Starship
test flights count even when they don't leave Earth orbit. A deep-space mission's
*launch* is fine as a story once it has flown (e.g. "Mars probe on its way").

## Each run

1. `git pull`, then list what is already on the site:

   ```
   python3 scripts/check_news.py --recent
   ```

   Don't repeat a story already listed. A new development on the same mission (e.g. a
   landing after the launch) is a new story.

2. Go through the whole article inbox and search for what it missed, as `ARTICLES.md` says. Write a story for
   **every real development**, newest and most important first. There is no limit per run or per topic,
   but each subject is covered **once** (see "One subject, one entry" in `ARTICLES.md`):
   - Search the web (WebSearch) across the topics: e.g. "NASA Moon news this week",
     "Mars rover new findings", "JWST discovery", "ESA deep space mission", "China lunar
     mission", plus anything big in the news. Search every topic in the table.
   - Look beyond the US: Europe, China, India, Japan and others.
   - A real development is a first, discovery, milestone, arrival, landing, decision, problem or fix.
     Other relevant, factual articles become links under "More articles".

3. For each story, pick **1–3 articles** as "Choosing the best 1 to 3" in `ARTICLES.md` explains, best first. Good sources: space agencies (NASA,
   ESA, JAXA, ISRO, CNSA via Xinhua/CGTN), observatories and universities, the mission team,
   and established outlets (Space.com, SpaceNews, Spaceflight Now, NASASpaceflight,
   The Planetary Society, Universe Today, Ars Technica, Reuters, AP, BBC, major newspapers).
   - Only `https://` links. Open each with WebFetch to confirm it loads, is about this story,
     is not paywalled and is not opinion (see `ARTICLES.md`).
   - The first article is the headline link, so make it the clearest one.

4. Write the **headline** (owner's request, Dec 28, 2026: every story has its own page with it as the title): our own
   words, at most 90 characters, factual, no question marks or teasers, saying what happened ("Gaia data points to a
   second planet at Proxima Centauri"). Never copy the source's headline.

   Then write the **summary**: 1–2 sentences, at most 280 characters, clear everyday words, factual and
   neutral, in your own words (never copy sentences). Say what happened; why it matters goes in `big_picture`.
   Attribute claims that aren't settled ("researchers say", "NASA expects"). No hype, no
   speculation. If the sources disagree or are thin, skip the story.

   Then write **`big_picture`** (owner's rule, Dec 28, 2026: every story has one). The site shows it under the
   summary as "**THE BIG PICTURE:**".
   - 1-2 plain sentences, at most 200 characters, in our own words. Don't type the label; the site adds it.
   - Say why the story matters: what it could lead to, what it could settle, a first or a record, or what is at stake.
   - Add something new. Never repeat the summary.
   - Explain facts from a source you opened, never our opinion, praise or a prediction of our own. Keep "could",
     "may" and "NASA says" when the source has them.
   - If the lead article doesn't say why it matters, look in the story's other sources or the mission's official page.

5. Save one file per story at `news/<date>-<short-slug>.json`, where `<date>` is the story
   date (the lead article's publish date, YYYY-MM-DD):

   ```json
   {
     "date": "2026-12-17T15:00:00Z",
     "topic": "Moon",
     "mission": "Artemis II",
     "headline": "Our own headline, at most 90 characters",
     "summary": "One or two clear sentences, at most 280 characters.",
     "big_picture": "Why it matters, in one or two sentences, at most 200 characters.",
     "articles": [
       {"title": "Headline as published", "url": "https://...", "site": "NASA",
        "published": "2026-12-17T15:00:00Z"}
     ],
     "added": "2026-12-18T14:00:00Z"
   }
   ```

   `mission` is optional (`""` if none). `published` may be `""` if unknown. `added` is the
   current UTC time.

6. Check, then publish:

   ```
   python3 scripts/check_news.py
   ```

   Fix everything it reports, then run `python3 scripts/article_inbox.py --check`. Commit **only the `news/`
   files, any `futures/` files and `article_log.json`** with a message like
   `News: Artemis II, Europa Clipper` and push to `main` (`git pull --rebase` and retry if
   rejected). Don't run `scripts/build.py` or commit `index.html`: the push starts the
   "Update launches" GitHub Action, which rebuilds the page.

7. End with a short summary: the stories added (topic and first words of each summary) and
   anything skipped, with the coverage report from `ARTICLES.md`.

If you look at the live site in a browser, open `https://orbitallspace.com/?count=off` in it first (see `README.md`).

## On the site

Every story has its own page for 90 days at `<section>/<file name>/` (for example
`deep-space-news/2026-12-26-proxima-c-gaia/`), with the headline, summary, The Big Picture, the sources and more stories.
After 90 days the build deletes the page and old links go to the section page (`404.html`). Owner's decision, Dec 28, 2026.

`SpaceX` stories go only on the SpaceX page (`spacex/`), never on the Deep space news page (owner's request,
Dec 26, 2026). They lead that page, together with any Future of Space story whose
summary names SpaceX. That page is about SpaceX news and innovation, with only its next launch at the end.
The home page shows the newest SpaceX story, then the 3 newest Deep space news stories, and the Deep space news page
(`deep-space-news/`) shows up to 200 from the last 90 days, then the "More articles" links by topic. Older files can stay in `news/`;
they simply stop showing.
