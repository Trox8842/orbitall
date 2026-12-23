# Deep space news: research procedure

This is the procedure the "OrbitAll deep space news" skill follows. It adds a few short,
sourced stories about exploration **beyond Earth orbit** to the **Deep space news** section
of the home page, so OrbitAll covers more than the launch schedule.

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

**Leave out:** launch schedules (the launch list covers them), routine Starlink batches and other
Earth-orbit satellites, routine ISS news, company finance, opinion pieces, and Elon Musk's
personal or political news. `SpaceX` stories are the exception to the Earth-orbit rule: Starship
test flights count even when they don't leave Earth orbit. At most 2 `SpaceX` stories per run, so
the section stays about deep space as a whole. A deep-space mission's
*launch* is fine as a story once it has flown (e.g. "Mars probe on its way").

## Each run

1. `git pull`, then list what is already on the site:

   ```
   python3 scripts/check_news.py --recent
   ```

   Don't repeat a story already listed. A new development on the same mission (e.g. a
   landing after the launch) is a new story.

2. Find **3–6 stories** from the **last 7 days** (newest and most important first):
   - Search the web (WebSearch) across the topics: e.g. "NASA Moon news this week",
     "Mars rover new findings", "JWST discovery", "ESA deep space mission", "China lunar
     mission", plus anything big in the news. 4–8 searches per run is typical.
   - Aim for a mix of topics and countries; no more than 2 stories on one topic per run.
   - Pick what a curious beginner would care about: firsts, discoveries, milestones,
     mission arrivals, landings, problems and fixes.

3. For each story, pick **1–3 articles**, best first. Good sources: space agencies (NASA,
   ESA, JAXA, ISRO, CNSA via Xinhua/CGTN), observatories and universities, the mission team,
   and established outlets (Space.com, SpaceNews, Spaceflight Now, NASASpaceflight,
   The Planetary Society, Universe Today, Ars Technica, Reuters, AP, BBC, major newspapers).
   - Only `https://` links. Open each with WebFetch to confirm it loads, is about this story,
     and is not paywalled.
   - The first article is the headline link, so make it the clearest one.

4. Write the **summary**: 1–2 sentences, at most 280 characters, plain English, factual and
   neutral, in your own words (never copy sentences). Say what happened and why it matters.
   Attribute claims that aren't settled ("researchers say", "NASA expects"). No hype, no
   speculation. If the sources disagree or are thin, skip the story.

5. Save one file per story at `news/<date>-<short-slug>.json`, where `<date>` is the story
   date (the lead article's publish date, YYYY-MM-DD):

   ```json
   {
     "date": "2026-12-17T15:00:00Z",
     "topic": "Moon",
     "mission": "Artemis II",
     "summary": "One or two plain-English sentences, at most 280 characters.",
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

   Fix everything it reports. Commit **only the `news/` files** with a message like
   `News: Artemis II, Europa Clipper` and push to `main` (`git pull --rebase` and retry if
   rejected). Don't run `scripts/build.py` or commit `index.html`: the push starts the
   "Update launches" GitHub Action, which rebuilds the page.

7. End with a short summary: the stories added (topic and first words of each summary) and
   anything skipped.

## On the site

`SpaceX` stories also lead the SpaceX page (`spacex/`), together with any Future of Space story whose
summary names SpaceX. That page is about SpaceX news and innovation, with only its next launch at the end.
The home page previews the 3 newest stories, and the Deep space news page
(`deep-space-news/`) shows up to 60 from the last 90 days. Older files can stay in `news/`;
they simply stop showing.
