# Social posts for X, Bluesky and Facebook: rules and templates

**Primary goal (owner, Dec 26, 2026): more views and newsletter subscribers from our content.** Be timely, clear and worth
sharing, and give readers a next step. Never trade facts for clicks. Details: `MANAGER.md`.

Accounts: X [@OrbitAll88](https://x.com/OrbitAll88), Bluesky
[@orbit-all.bsky.social](https://bsky.app/profile/orbit-all.bsky.social),
Facebook [OrbitAll](https://www.facebook.com/OrbitAllSpace).

**The owner posts once a day, at about 12 PM Eastern** (work schedule), and pastes the posts
himself. So every post must be true for someone reading it at noon Eastern, and covers
launches from **that noon to the next noon**.

**Evening posts are extra** (owner's request, Dec 26, 2026): at about 7 PM Eastern he can post what changed since
noon. See "Evening posts" below.

**Story posts are extra**: on Mondays, Wednesdays and Thursdays at 9 AM Eastern he also posts one
random story from the website (template 6, owner's request, Dec 22, 2026). Once the pages have more
stories, he plans to go to five days a week.

**"Why it matters" posts are extra** (owner's request, Dec 28, 2026): they come with the noon posts on days with a good
one. Template 8.

**Every post also gets a Facebook version** (owner's request, Dec 30, 2026): whatever is written for X and Bluesky (noon,
evening, story, "why it matters", scheduled event, anniversary, week ahead) comes with the same content for Facebook. Template 9.

## Get the facts

```
python3 scripts/social_queue.py                    # today (or --date YYYY-MM-DD)
python3 scripts/social_queue.py --count post.txt   # length the way X counts it
```

It lists the launches before the next noon (best first, with the wording to use), results
from the last 24 hours, and news stories added in the last 24 hours.

### Scheduled events (check every day)

`social_queue.py` knows only launches and newly added stories, so it can't see these (owner's request, Dec 29, 2026, after
a spacewalk was missed). For every noon run, search the web for events due **from that noon to the end of the next day**:
spacewalks, dockings and undockings, crew returns and splashdowns, landings, flybys, orbit arrivals and big engine tests.

- Start with NASA's live coverage schedule, NASA's space station blog and SpacePolicyOnline's calendar, then one search
  for events outside the US. About 5 searches and page fetches is enough.
- Read website stories from the last 14 days for dates that are coming up ("a third spacewalk on Dec. 29").
- Open a source from the agency or company to confirm the date and time. "No earlier than" stays in the post.
- Post it **before it starts**, with template 10. An event at 7 AM tomorrow goes in today's noon posts, because tomorrow's
  noon is too late. If it is already under way at noon, say when it began.
- An earlier post about the same mission doesn't rule it out: a new event is new information.
- Log it by adding `{"slug": "event:<short-name>", "date": "<YYYY-MM-DD posted>"}` to `social_log.json`.
- Nothing scheduled is a fine answer. Skip routine work, such as cargo ship undockings.

## What to post

**No daily limit** (owner's decision, Dec 26, 2026: timely information is what will make the site succeed).
Write a post for everything below that is worth telling, the most important first, so he can stop early on a busy day:

1. **Every notable launch** before the next noon, each in its own post. Template 2 is only for two launches
   less than an hour apart.
2. **Big news or a notable result**: a first, a landing or arrival, a major discovery, a
   crewed flight, a failure that matters, a Starship flight. One post for each, starting
   with the one that a curious beginner would care about most.
3. **Every routine launch** (a Falcon 9 Starlink batch, for example), each in its own post, even on days with
   bigger news. Skip launches with an unknown payload.

4. **Every notable scheduled event** from the check above (template 10). One that starts before the next noon goes ahead of
   the news.

On Mondays, the week-ahead post comes first, then all of the above. Never post the same launch or story twice
in a day, and don't add filler to make more posts. If there is
nothing worth posting, don't post.

## Evening posts (about 7 PM Eastern, every day)

```
python3 scripts/social_queue.py --evening             # only what changed since the noon posts
python3 scripts/social_queue.py --log-launch <slug>   # after writing a result post
```

News while people are still talking about it. In this order:

1. **Results** of launches since noon (template 3).
2. **Moved launches** that the noon posts gave a time for (template 7), and launches added since noon (template 1).
3. **Big news** added or confirmed since noon (template 4). Always look up the result of any event due today, and of any
   `event:` line in `social_log.json` from the last 2 days: a result is new information, so post it once confirmed.
4. **Events announced since noon** that start before the next noon (template 10).

Every post must be true for someone reading it at 7 PM Eastern. Don't repeat a noon post: a launch comes back only with a
result or a new time. Don't post a result until it is confirmed. If nothing changed, there is no evening post and no message.
Each post gets its Facebook version (template 9).
Log each result with `--log-launch` and each website story with `story_post.py --log`, so noon doesn't repeat them.

## Templates

### 1. Launch

```
<flag> Launching <this afternoon / tonight>: <Launch name> at <time> ET.
<Why it matters, one line.>
Watch live + your local time: https://orbitallspace.com/#<slug>
#<RocketOrAgency> #SpaceLaunch
```

- Before 6 PM ET the same day: "this afternoon". From 6 PM: "tonight".
- Launches the next morning: "Early tomorrow" (before 7 AM ET) or "Tomorrow morning", with the
  weekday: `<flag> Early tomorrow: <Launch name> is set for <time> ET <weekday>.`
- No stream listed yet: write "Countdown + your local time:" instead of "Watch live".
- Time known only to the hour: "around <time> ET".
- **Picture** (owner's request, Dec 28, 2026): attach the Rocket liftoff picture,
  `images/social/rocket-liftoff.jpg`, to every launch post (templates 1, 2 and 7). Tell the owner to attach it;
  on Bluesky he removes the link preview card first. Story posts keep their own pictures (template 6).

### 2. Two launches

```
🚀 Two launches tonight (ET):

<flag> <time>: <short name>, <what it does>
<flag> <time>: <short name>, <what it does>

Countdowns in your local time: https://orbitallspace.com/
#<Rocket> #SpaceLaunch
```

### 3. Result

```
<✅ Success / ⚠️ Result>: <Launch name>. <One line on what happened, only if confirmed.>
<Why it matters, one short line.>
Mission briefing: https://orbitallspace.com/#<slug>
#<RocketOrAgency> #SpaceLaunch
```

Only after the result is in the launch data or in a reliable source you opened. Never guess.

### 4. Big news

```
<emoji> <What happened, one plain sentence.>
<Why it matters, one line.> (Source: <NASA / ESA / outlet>)

<One question anyone can answer.> <Our quick answer.>

👉 Read more space articles and get launch times on our website: https://orbitallspace.com/deep-space-news/
#<MissionOrAgency> #Space
```

- **End with a question** (owner's request, Dec 22, 2026), so people reply. One short question a
  beginner can answer in a few words, with no right answer: a choice ("Moon or Mars first?") or a
  personal one ("Would you ride one?"). Not a quiz, and nothing that invites a political argument.
- **Answer it ourselves** (owner's request, Dec 27, 2026), so the post sounds like a conversation. Right after the
  question, on the same line, in 2 to 8 words, as "we" or "our": "We'd pick Saturn, for the rings." "Our vote: Europa."
  - A light preference that leaves room to disagree. Never a view on the news itself, politics, or one company or country
    against another, and never a made-up personal story. Any fact in it must be true.
  - Vary the wording, and don't repeat a recent question or answer.
  - The owner's own view (Dec 27, 2026): the next big step in space is permanent infrastructure on the Moon. When a
    question touches on that, answer with it, as a theory and not a fact.
- Leave the question and the answer out when the news is serious: a failure with injuries or a loss, or a weapon.
- **Every news post has the 👉 call to action** (owner's request, Dec 23, 2026). "Space articles" can name
  the topic instead ("Moon articles"). Never drop it.
- Too long? First shorten the news lines, then the question, then the call to action to "👉 Read more space articles on our
  website:". Never drop the source or a "may".
- Link to the story's own page, `https://orbitallspace.com/<section>/<file name>/` (for example
  `https://orbitallspace.com/deep-space-news/2026-12-26-proxima-c-gaia/`), so readers land on the story, not a long list.
  Story pages last 90 days; for an older story link its section page. If it isn't on OrbitAll,
  link to the original article with "More:" instead of the call to action.
- Emoji by topic: 🌙 Moon, 🔴 Mars, 🪐 planets and exoplanets, ☄️ asteroids and comets, ☀️ Sun,
  🔭 telescopes, 🛰️ deep space, 🚀 SpaceX, 🧑‍🚀 human spaceflight.
- Keep "may", "researchers say" and "if confirmed" when the source has them. For an unconfirmed discovery, put the "may" words
  in capitals (see Rules).

### 5. Week ahead (Monday at noon)

```
🚀 This week on OrbitAll: <N> launches.

Top picks (ET):
<flag> <short name>: <Day time>
<flag> <short name>: <Day time>
<flag> <short name>: <Day time>

Full schedule, countdowns and where to watch: https://orbitallspace.com/
#SpaceLaunch
```

Count only launches that are still to come at noon Monday.

### 6. Story from the website (Monday, Wednesday and Thursday at 9 AM)

```
python3 scripts/story_post.py                 # picks a random story that hasn't been used
python3 scripts/story_post.py --check post.txt
python3 scripts/story_post.py --log <slug>    # after the post is written; commit social_log.json
```

```
<emoji> <What happened, one plain sentence.> <A second short one if it fits.>

<One question anyone can answer.> <Our quick answer.>

👉 Read more space articles and get launch times on our website: <LINK from the script>
#<MissionOrTopic> #Space
```

- Use the picked story, whatever it is: random is the point. Pick again only if a newer story on the
  site contradicts it, or it was in a noon post this week.
- The story may be weeks old. Don't write "just", "today" or "breaking" unless it happened in the last
  2 days, and make sure any "planned for" date hasn't passed.
- **Every story post has a call to action** (owner's request, Dec 23, 2026): the 👉 line tells people to
  read more articles and get information on the website. Never drop it. "Space articles" can name the
  topic instead ("Read more Moon articles and get launch times on our website:").
- If the post is too long, first shorten the story, then the question, then the call to action to "👉 Read more space
  articles on our website:". Don't go shorter than that.
- **Picture:** the script names one of the five OrbitAll pictures in `images/social/` for the story's topic
  (Rocket launch, Satellites and Earth, Moon, Mars, Deep space). Tell the owner which one to attach. On
  Bluesky he removes the link preview card first, because a post shows a picture or the card, not both.
- **Facebook:** add the Facebook version after the post (template 9).
- The question and our quick answer follow template 4's rules. Example of the style:

  ```
  🚀 SpaceX caught an entire Starship, booster and ship: a first for an orbital rocket.

  What's the next big step in space? Our theory: permanent infrastructure on the Moon.

  👉 Read more SpaceX articles and get launch times on our website: https://orbitallspace.com/spacex/
  #Starship #SpaceX
  ```
- A noon big-news post should not repeat a story from `social_log.json` used in the last 7 days, and
  should be logged with `--log` too when the run is allowed to push.

### 7. Launch moved (evening)

```
🕒 New time: <Launch name> is now set for <time> ET <tonight / weekday>.
<Why it matters, one short line.>
Countdown + your local time: https://orbitallspace.com/#<slug>
#<RocketOrAgency> #SpaceLaunch
```

If there is no new time yet, write "<Launch name> won't launch tonight. A new date hasn't been set." Give a reason for the
delay only if the launch company or agency has said it.

### 8. Why it matters (with the noon posts, only on days with a good one)

The first post says what happened. This one explains why it matters, in our own words. The orbitall-why-it-matters
skill has the full steps; these rules win.

```
<emoji> Why <launch or story> matters: <the point in a few words>.

<One or two plain sentences that explain it.>

<One question anyone can answer.> <Our quick answer.>

👉 Read more <topic> articles: <LINK to the story>
#<MissionOrTopic>
```

For a launch, the link line is "👉 Launch time: https://orbitallspace.com/#<slug>".

- **How many:** at most one news story a day and two launches a week (Monday to Sunday). No strong "why" means no post. Don't fill the gap.
- **News:** pick from stories in `news/` and `futures/` whose `added` date is in the last 3 days, whatever the category. If two are
  equal, take the category that has waited longest. Leave out space defense, injuries or deaths, legal and regulatory
  fights, and company finance.
- **Launches:** only one with something that sets it apart. The shared Starlink note is true of every batch, so it isn't enough.
- **Open a source** and find a fact the first post left out. Explain facts; the only preference is the quick answer.
- **Never on the same day** as another post about that story or launch, including the week-ahead list and launch day.
- **Once per story or launch.** This is the one exception to the 7-day rule in template 6, because it says something new.
- **Log it** in `social_log.json` as `{"slug": "why:<slug>", "date": "<day it is to be posted>"}` when it is handed over, by editing the file
  (`--log` doesn't take the `why:` form). Skip anything that already has a `why:` line.
- Check the length with `python3 scripts/story_post.py --check post.txt`. The question and answer follow template 4's rules.
- **Picture:** the one for the story's topic (template 6); for satellite launches, Satellites and Earth.

### 9. Facebook (a version of every X and Bluesky post)

Owner's request, Dec 30, 2026 (it replaces the 3 posts a week): **every post written for X and Bluesky also gets a Facebook
version with the same content**, in the same message, whichever task or skill writes it. The owner pastes it himself.

```
<emoji> <The news in one to three sentences.>

THE BIG PICTURE: <why it matters, one to three sentences.>

<One short question anyone can answer.> <Our quick answer.>
```

- **Same content, Facebook's shape.** Same story, facts, times, question, quick answer and picture as the X post. Use the extra room
  for the source's "why". Any added fact must come from the site's data or a source you opened.
- **No links, not even "orbitallspace.com", and no 👉 line.** Facebook limits many Pages to 2 linked posts or comments a month, first
  comments included. Suggest at most 2 linked posts a month, for the biggest story or the newsletter sign-up, and label them "uses a link".
- 40 to 90 words. No hashtags needed. The 280-character limit doesn't apply.
- Keep every rule of the X post: "may" words and capitals for unconfirmed discoveries, "awaits peer review", classified missions, and no
  question or quick answer when the news is serious. Write out the date with the weekday, because Facebook shows posts for days.
- Lists (week ahead, two launches): keep the list, drop the link, and use THE BIG PICTURE for the launch that matters most.
- **Handing over:** right after each X and Bluesky post, in its own code block labeled "Facebook". Say which to post first, and which can
  wait for another day. Launches, results and scheduled events can't wait.
- **Log it** as `fb:<slug>` in `social_log.json` (`fb:launch:<slug>`, `fb:why:<slug>`, `fb:event:<name>`), by editing the file, in every run
  that may push. Before writing, check the log: the same post never goes on Facebook twice. A result, a new time or a
  "why it matters" post is new information, so it may follow an earlier post on that subject.
- Launch posts: check the time again just before sending, as for every post.
- The Page opened on Dec 29, 2026, as a 60-day trial: around Feb 27, 2027, the manager reviews followers, sign-ups and visits with him.
  The manager reviews the reach every Sunday (`MANAGER.md`); its findings there shape this template.
- **Already handed over:** Artemis III at the pad (Dec 30) and New Horizons at Arrokoth (Fri Jan 1): don't write them again. The Starlink
  15-19 post for Sat Jan 2 is on hold, because the launch lost its date on Dec 30: write a new one when it has a date.

### 10. Scheduled event (before it starts)

```
<emoji> <Tomorrow / Today / Tonight> at <time> ET: <what will happen, one plain sentence.>
<Why it matters, one line.> (Source: <NASA / ESA / outlet>)

<One question anyone can answer.> <Our quick answer.>

👉 <Watch live: LINK to the official stream | Read more: LINK to our story>
#<MissionOrAgency> #Space
```

- Use our story's link if OrbitAll has one, otherwise the official stream or event page.
- For the next day, name the weekday too: "Tomorrow (Tuesday) at 7:30 AM ET".
- The question and quick answer follow template 4, and are left out when the event is serious.
- Say "planned" or "set for". Times slip, so check again just before handing the post over.

## GIFs (suggest a matching one)

Owner's request, Dec 31, 2026: when a GIF below matches a post's subject, suggest it with the post. Most posts won't have a match;
then the post keeps its usual picture.

**Always say which it is** (owner's request, Jan 1, 2027): check every post against the list, and under each one write either
"GIF option:" or "No GIF match". If a GIF matches but its credit line doesn't fit in 280 characters, still offer it for Facebook.

- **A real match only.** "Fits" means the same mission, rocket, object or subject. Never one rocket's GIF for another rocket's launch, and
  never an old event shown as if it were the new one.
- **How to hand it over:** under the post, "GIF option:" with its name and link. It replaces the picture, because X allows one GIF and
  nothing else with it. Still name the usual picture, as the fallback.
- **Credit is required.** Put the credit line, word for word, in the X and Bluesky post and in the Facebook version, and count it in the 280
  characters. If it doesn't fit without cutting the source, a "may" or the call to action, use the usual picture. Keep "Artist's concept" and "Simulation".
- **X column:** "computer only" is over or close to the phone app's 5 MB limit, so tell the owner to post it from a computer. "No" means X may
  refuse it: suggest it for Facebook only. Uploads to Bluesky and Facebook haven't been tested yet.
- Don't suggest the same GIF twice within 14 days. Check `social_log.json` and add `{"slug": "gif:<short-name>", "date": "<YYYY-MM-DD>"}` in runs
  that may push.
- Use only GIFs on this list. Adding one follows the license rules in `PHOTOS.md`.
- With previews, for the owner: https://claude.ai/artifact/G8vAdXeRMRztHsPMpUNiWu (private to him).

| GIF | Fits | Size, X | Credit line |
|---|---|---|---|
| [Apollo 11 ignition, looking down](https://upload.wikimedia.org/wikipedia/commons/0/00/1969-Apollo-11-Saturn-V-Launch-Pad-Camera-4.gif?download) | Apollo 11, Saturn V, Apollo anniversaries | 6.1 MB, no (over 350 frames) | Credit: NASA |
| [Apollo 11 ignition, pad level](https://upload.wikimedia.org/wikipedia/commons/a/a4/Apollo-11-Saturn-V-Launch_Camera-E8.gif?download) | Apollo 11, Saturn V, Apollo anniversaries | 5.7 MB, no (over 350 frames) | Credit: NASA |
| [Saturn V stage separation, from a distance](https://upload.wikimedia.org/wikipedia/commons/b/b2/Saturn_StageSepBApollo4_SA501.gif?download) | Apollo 4, Saturn V, stage separation | 1.0 MB, yes | Credit: NASA |
| [Saturn V stage separation, from on board](https://upload.wikimedia.org/wikipedia/commons/6/6a/Saturn_StageSepA_Apollo4_SA501.gif?download) | Apollo 4, Saturn V, stage separation | 6.0 MB, no (over 350 frames) | Credit: NASA |
| [F-1 engine test firing](https://upload.wikimedia.org/wikipedia/commons/4/48/F1-Firing-Test.gif?download) | Saturn V, F-1 engines | 6.9 MB, computer only | Credit: NASA |
| [Artemis II launch, seen from orbit](https://upload.wikimedia.org/wikipedia/commons/e/e8/The_Artemis_II_Launch_%28NESDIS_2026-12-02_20260401223255-20260401224155_g19_abi_meso_dayfire_artemisdayfire_labels%29.gif?download) | Artemis II | 3.1 MB, yes | Credit: NOAA |
| [Perseverance launch, seen from orbit](https://upload.wikimedia.org/wikipedia/commons/e/e4/NASA%27s_Perseverance_lifts_off_%28CIRA_2020-07-30%29.gif?download) | Perseverance (its launch) | 10.0 MB, computer only | Credit: CSU/CIRA & NOAA |
| [Vega-C night launch](https://upload.wikimedia.org/wikipedia/commons/1/18/Smile_lifts_off_into_space_%28artist_impression%2C_GIF%29_ESA518225.gif?download) | Smile, Vega-C | 8.1 MB, computer only | Artist's concept. Credit: ESA, CC BY-SA 3.0 IGO |
| [Black hole, full turn](https://upload.wikimedia.org/wikipedia/commons/7/78/BH_Accretion_Disk_Sim_360_Continuous.gif?download) | Black holes | 7.0 MB, computer only | Simulation. Credit: NASA's Goddard Space Flight Center/Jeremy Schnittman |
| [Asteroid Bennu rotating](https://upload.wikimedia.org/wikipedia/commons/4/47/Bennu_rotation_PolyCam_2018-12-02.gif?download) | Bennu, OSIRIS-REx | 7.1 MB, computer only | Credit: NASA/Goddard/University of Arizona |
| [New moon found at Uranus](https://upload.wikimedia.org/wikipedia/commons/4/4a/S2025_U1_discovery_video.gif?download) | Uranus, its moons | 1.3 MB, yes | Credit: NASA, ESA, CSA |
| [Spokes in Saturn's rings](https://upload.wikimedia.org/wikipedia/commons/6/60/Saturn_ring_spokes_animation.gif?download) | Saturn, its rings, Cassini | 11.1 MB, computer only | Credit: NASA/JPL/Space Science Institute |
| [X2.5 solar flare in three colors](https://upload.wikimedia.org/wikipedia/commons/b/bc/February_16%2C_2024_X2_5_Solar_Flare_%28SVS14531%29.gif?download) | Solar flares, the Sun | 2.7 MB, yes | Credit: NASA's Scientific Visualization Studio/SDO |
| [Interstellar comet 3I/ATLAS](https://upload.wikimedia.org/wikipedia/commons/5/5c/NavCam_images_of_Comet_3I-ATLAS_ESA519351.gif?download) | 3I/ATLAS | 2.0 MB, yes | Credit: ESA, CC BY-SA 3.0 IGO |
| [Ultra-hot planet KELT-9b](https://upload.wikimedia.org/wikipedia/commons/7/73/PIA21472-16-KELT9b-20200124.gif?download) | KELT-9b, or exoplanets in general if the post names KELT-9b | 4.4 MB, yes | Artist's concept. Credit: NASA/JPL-Caltech |
| [Perseverance, first drive on Mars](https://upload.wikimedia.org/wikipedia/commons/4/48/PIA24490-MarsPerseveranceRover-FirstDrive-GIF-20210305.gif?download) | Perseverance (the rover) | 3.6 MB, yes | Credit: NASA/JPL-Caltech |
| [Moon crossing in front of Earth](https://upload.wikimedia.org/wikipedia/commons/5/50/Dscovrepicmoontransitfull.gif?download) | Earth, the Moon, DSCOVR | 9.4 MB, computer only | Credit: NASA/EPIC |
| [Satellites and debris around Earth](https://upload.wikimedia.org/wikipedia/commons/b/bc/Distribution_of_space_debris_around_Earth_ESA292450.gif?download) | Space debris, crowded orbits, satellite numbers | 5.0 MB, computer only | Credit: ESA, CC BY-SA 3.0 IGO |
| [Earth from the space station](https://upload.wikimedia.org/wikipedia/commons/4/4b/ISS_STREAM_CAM_A1_HD_21080321_002_TIMELAPSE_13S_GIF.gif?download) | Space station, views of Earth | 9.1 MB, computer only | Credit: NASA, timelapse by Alain Van den Hende |
| [Eclipse shadow crossing Earth](https://upload.wikimedia.org/wikipedia/commons/9/9d/GOES-16_GeoColor_view_of_the_total_solar_eclipse_that_passed_through_the_southern_hemisphere_%28CIRA_2019-07-02%29.gif?download) | Solar eclipses, GOES satellites | 14.3 MB, computer only | Credit: CSU/CIRA & NOAA |
| [GPS satellite orbits](https://upload.wikimedia.org/wikipedia/commons/4/4b/Animation_of_GPS_satellite_orbits.gif?download) | GPS satellites and launches | 4.5 MB, yes | Credit: Phoenix7777/Wikimedia Commons, CC BY-SA 4.0 |
| [Satellite opening its solar panels](https://upload.wikimedia.org/wikipedia/commons/f/f2/Smile_deploys_its_solar_panels_%28artist_impression%2C_GIF%29_ESA518227.gif?download) | Smile | 6.6 MB, computer only | Artist's concept. Credit: ESA, CC BY-SA 3.0 IGO |
| [Crew Dragon docking](https://upload.wikimedia.org/wikipedia/commons/1/10/SpaceX%27s_first_reused_Crew_Dragon_Endeavour%2C_docks_at_International_Space_Station_%28ISS%29_-_25544U.gif?download) | Crew Dragon, dockings | 11.3 MB, computer only | Credit: NASA |
| [Small satellite released from the station](https://upload.wikimedia.org/wikipedia/commons/2/29/UPSat_deployment_from_ISS.gif?download) | Cubesats, small satellites | 8.0 MB, computer only | Credit: UPSat team, CC BY-SA 4.0 |

## Rules

- **Never tell readers our writing is simple**: no "plain English", "plain language", "explained simply" or the like
  (owner's rule, Dec 28, 2026). This goes for X, Bluesky, Facebook and profile bios. `--count` flags it.
- 280 characters at most, counted with `--count`. That also fits Bluesky (300). Facebook has its own length (template 9).
- Two hashtags at most: the rocket, mission, company or agency (#Starship, #Ariane6, #NASA) and
  one general tag (#SpaceLaunch, #RocketLaunch or #Space).
- Classified missions: say "classified mission" and nothing more about the payload.
- Launches move: check times on the day, never reuse a draft without checking.
- Facts only from the site's data or a source you opened. In your own words.
- **Unconfirmed discoveries: put the "not sure yet" words in capitals** (owner's request, Dec 28, 2026), so readers see that it
  isn't confirmed: "Webb MAY HAVE FOUND 3 moons around a young, Jupiter-like world. If confirmed, ..." This goes for any
  type of discovery, in every post (noon, evening and story). Capitalize only those few words ("MAY HAVE FOUND",
  "MAY BE", "POSSIBLE"), once per post, and never on something that is confirmed. Never cut them to save space.
- Same friendly, plain tone as the newsletter. No hype.
- Leave out politics, company finance, rumors and opinion. The one exception is the light preference in our quick answer
  (template 4).
