# Social posts for X and Bluesky: rules and templates

Accounts: X [@OrbitAll88](https://x.com/OrbitAll88), Bluesky
[@orbit-all.bsky.social](https://bsky.app/profile/orbit-all.bsky.social).

**The owner posts once a day, at about 12 PM Eastern** (work schedule), and pastes the posts
himself. So every post must be true for someone reading it at noon Eastern, and covers
launches from **that noon to the next noon**.

## Get the facts

```
python3 scripts/social_queue.py                    # today (or --date YYYY-MM-DD)
python3 scripts/social_queue.py --count post.txt   # length the way X counts it
```

It lists the launches before the next noon (best first, with the wording to use), results
from the last 24 hours, and news stories added in the last 24 hours.

## What to post

At most **two posts a day**, the most important first:

1. **Notable launch** before the next noon. Two notable launches go in one post.
2. **Big news or a notable result**: a first, a landing or arrival, a major discovery, a
   crewed flight, a failure that matters, a Starship flight. Pick the one that a curious
   beginner would care about most.
3. **Routine launch** (a Starlink batch, for example) only when there is nothing above.
   Skip launches with an unknown payload.

On Mondays, the week-ahead post comes first, plus at most one of the above. If there is
nothing worth posting, don't post.

## Templates

### 1. Launch

```
<flag> Launching <this afternoon / tonight>: <Launch name> at <time> ET.
<Why it matters, one line.>
Watch live + your local time: https://trox8842.github.io/orbitall/#<slug>
#<RocketOrAgency> #SpaceLaunch
```

- Before 6 PM ET the same day: "this afternoon". From 6 PM: "tonight".
- Launches the next morning: "Early tomorrow" (before 7 AM ET) or "Tomorrow morning", with the
  weekday: `<flag> Early tomorrow: <Launch name> is set for <time> ET <weekday>.`
- No stream listed yet: write "Countdown + your local time:" instead of "Watch live".
- Time known only to the hour: "around <time> ET".

### 2. Two launches

```
🚀 Two launches tonight (ET):

<flag> <time>: <short name>, <what it does>
<flag> <time>: <short name>, <what it does>

Countdowns in your local time: https://trox8842.github.io/orbitall/
#<Rocket> #SpaceLaunch
```

### 3. Result

```
<✅ Success / ⚠️ Result>: <Launch name>. <One line on what happened, only if confirmed.>
<Why it matters, one short line.>
Mission briefing: https://trox8842.github.io/orbitall/#<slug>
#<RocketOrAgency> #SpaceLaunch
```

Only after the result is in the launch data or in a reliable source you opened. Never guess.

### 4. Big news

```
<emoji> <What happened, one plain sentence.>
<Why it matters, one line.> (Source: <NASA / ESA / outlet>)
More: https://trox8842.github.io/orbitall/deep-space-news/
#<MissionOrAgency> #Space
```

- Link to the page the story is on: `deep-space-news/` or `spacex/`. If it isn't on OrbitAll,
  link to the original article instead.
- Emoji by topic: 🌙 Moon, 🔴 Mars, 🪐 planets and exoplanets, ☄️ asteroids and comets, ☀️ Sun,
  🔭 telescopes, 🛰️ deep space, 🚀 SpaceX.
- Keep "may", "researchers say" and "if confirmed" when the source has them.

### 5. Week ahead (Monday at noon)

```
🚀 This week on OrbitAll: <N> launches.

Top picks (ET):
<flag> <short name>: <Day time>
<flag> <short name>: <Day time>
<flag> <short name>: <Day time>

Full schedule, countdowns and where to watch: https://trox8842.github.io/orbitall/
#SpaceLaunch
```

Count only launches that are still to come at noon Monday.

## Rules

- 280 characters at most, counted with `--count`. That also fits Bluesky (300).
- Two hashtags at most: the rocket, mission, company or agency (#Starship, #Ariane6, #NASA) and
  one general tag (#SpaceLaunch, #RocketLaunch or #Space).
- Classified missions: say "classified mission" and nothing more about the payload.
- Launches move: check times on the day, never reuse a draft without checking.
- Facts only from the site's data or a source you opened. In your own words.
- Same friendly, plain tone as the newsletter. No hype.
- Leave out politics, company finance, rumors and opinion.
