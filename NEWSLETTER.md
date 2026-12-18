# Weekly newsletter: template and procedure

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
and last week's results, straight from the website's data. Use only these facts and the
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

## ✅ Last week

<Two or three sentences: how many launches, the notable results, anything that failed or
was delayed. Use only results the data confirms; say "results still to be confirmed" for
the rest.>

Times are US Eastern. The full schedule, in your own time zone, with live countdowns and
where to watch: https://trox8842.github.io/orbitall/

Have a question or a launch you'd like covered? Just reply.

Clear skies,
<owner's name>
OrbitAll
```

## Rules

- About 350–500 words (a five-minute read). Plain, friendly, never condescending. No hype
  words ("insane", "epic"), no exclamation marks in more than one place.
- Facts only from `newsletter_data.py`. Links only from its output (watch links and
  OrbitAll links) and the OrbitAll home page.
- Keep the section names and order exactly as above, every week.
- Times as Eastern time, as the data shows them. Dates not yet firm: "date to be confirmed".
- Emoji only in the section headings and the flags.
- Leave `<owner's name>` for the owner to fill in, unless they have given their name.
