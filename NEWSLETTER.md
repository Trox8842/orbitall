# Weekly newsletter: template and procedure

**Primary goal (owner, Dec 26, 2026): more views and newsletter subscribers from our content.** Be timely, clear and worth
sharing, and give readers a next step. Never trade facts for clicks. Details: `MANAGER.md`.

OrbitAll's newsletter goes out every **Monday at 7:00 AM Eastern**. The "OrbitAll weekly
newsletter draft" scheduled task writes it every **Sunday at 4 PM Eastern** from this
template, and the owner reviews it and sends it from Buttondown. The subscribe panel
promises "Five minutes a week to know what's launching, where to watch, and what it
means for us here on Earth", so every issue must keep that promise: short, regular,
and the same shape every week.

## Get the facts

```
python3 scripts/newsletter_data.py
```

This prints next week's launches (Monday to Sunday, Eastern time), ranked best first,
last week's results, and the deep space stories added to the site since last week's
draft, straight from the website's data. Use only these facts and the
Why-it-matters notes it shows. Never add launches, dates, times or results it does not
list. Check the "Launch data last updated" line: if it is more than a day old, say so in
your summary to the owner.

## Pick the Top 3

Start from the ranking, then use judgment: prefer launches with a confirmed time, a
Why-it-matters note, a live stream, or broad appeal (crewed flights, Moon and Mars
missions, new rockets, big science or weather satellites). At most one routine Starlink
batch in the Top 3, and only if the week is quiet. A classified mission can be in the Top 3
if it is notable; label it "Classified mission" and only say what is public.

If a Top 3 launch has no Why-it-matters note, write one plain sentence from its mission
description. Do not guess at benefits the data doesn't support.

## Pick the deep space stories

The site's second signup panel promises "the week's biggest deep space stories, in one
short email every Monday", so every issue has this section. Pick 2 or 3 from the script's
DEEP SPACE list: discoveries and firsts before routine updates, and different topics where
you can. Skip a story that ran in last week's issue if you can see that issue. Check each
summary's dates still read correctly on Monday (a "due on Dec. 23" story is in the past by
Dec. 28): say what was planned and when, and never state that it happened unless the
summary says so. If the list is empty, write "A quiet week in deep space." and link to the
Deep space news page.

## Template (Markdown, pasted into Buttondown)

```
Subject: Mission Briefing: <biggest launch, short> + <N> more launches this week

Hi there,

<One sentence on the week's highlight, friendly and concrete.>

## 🚀 This week's top 3

**1. <flag> <Launch name>**
<Day, time ET> · <Rocket> from <place>
<Why it matters, 1–2 sentences.>
[Watch live](<watch link>) · [Mission briefing](<OrbitAll link>)

**2. …** (same format)

**3. …** (same format)

## 🛰️ Also launching

- <flag> <Launch name>: <Day, time ET>
- … (every other launch with a set date; at most 8 lines, then "and <N> more on OrbitAll")

## 🔭 Deep space this week

- **<Mission or topic>:** <one or two plain sentences from the summary.> [Read more](<article link>)
- … (2 or 3 stories)

[All deep space news](https://orbitallspace.com/deep-space-news/)

## ✅ Last week

<Two or three sentences: how many launches, the notable results, anything that failed or
was delayed. Use only results the data confirms; say "results still to be confirmed" for
the rest.>

Times are US Eastern. The full schedule, in your own time zone, with live countdowns and
where to watch: https://orbitallspace.com/

Have a question or a launch you'd like covered? Just reply.

Clear skies,
<owner's name>
OrbitAll
```

## Rules

- About 400–550 words (a five-minute read). Plain, friendly, never condescending. No hype
  words ("insane", "epic"), no exclamation marks in more than one place.
- Facts only from `newsletter_data.py`. Links only from its output (watch links,
  article links and OrbitAll links) and the OrbitAll home page.
- Keep the section names and order exactly as above, every week.
- Times as Eastern time, as the data shows them. Dates not yet firm: "date to be confirmed".
- Emoji only in the section headings and the flags.
- Leave `<owner's name>` for the owner to fill in, unless they have given their name.
