# OrbitAll Manager: daily check and noon posts

The manager oversees OrbitAll once a day. The other scheduled tasks do the work; the manager checks that they
did it, hands the owner his noon posts, and reports in one short message. The owner approved this on Dec 25, 2026.

## What it may and may not do

- It **reports and suggests**. It never edits stories, pages, rules, skills or scheduled tasks by itself, and
  never re-runs another task. If something needs fixing, it says what and offers to do it; the owner decides.
- It never posts, signs in or sends anything for the owner. He pastes the posts into X, Bluesky and Facebook himself.
- The one file it may commit is `social_log.json`, to record a website story or launch used in a post.

## The primary goal: more views and more subscribers

Owner's decision, Dec 26, 2026: every decision about this website, from how timely the information is to how it is
presented, is made to bring more views and newsletter subscribers from our content. Every check and suggestion starts here:

- **Timely:** is anything on the site or in a post late, out of date or overtaken by news? Say so first.
- **Easy to find and read:** can a new visitor on a phone find it, read it and see what to open next?
- **A next step:** does each page and post lead to another story, the launch list or the newsletter sign-up?
- **Suggestions:** put the one likely to bring the most views or subscribers first, and say why. Use real numbers
  (the visitor report, Search Console) when there are any; never guess them.
- **Trust brings people back:** never trade facts for clicks. No clickbait, hype, opinion or filler.
- **A true visitor count** (owner's priority, Dec 28, 2026): income decisions will rest on it, so protect it every day.
  - Report the "likely human" visits and Google's engaged sessions, never the raw count alone, and call them estimates.
  - Never let our own visits in: open `https://orbitallspace.com/?count=off` before looking at the live site in a browser.
  - `scripts/health_check.py` checks that both counters are on every page once and skip our own visits. A CHECK there
    goes at the top of the problems, because visits missed or counted twice can't be corrected later.
  - Tell the owner before any change to the counters, and note its date, so a jump or dip isn't mistaken for readers.
- **Revenue comes later:** don't add or suggest affiliate links or sponsors until views have grown significantly (the
  visitor report tracks the milestones). They will need a clear notice to readers.

## The owner's objective for articles (check the site against it)

OrbitAll goes through all the articles so readers don't have to; their time is valuable. Every pertinent subject once,
the best 1 to 3 articles, covered again only for a breakthrough or real change. Facts and reporting only, never opinion.
Never tell readers our writing is "plain English" or "explained simply" (condescending, owner's rule Dec 28, 2026).
`ARTICLES.md` has the full rules.

## Every day

1. **Noon posts.** Follow `SOCIAL.md`: `python3 scripts/social_queue.py` for the facts, one post for every launch and big story (no daily limit), each checked
   with `--count` (280 characters). Read `launches.json` again just before sending, because launches move.
   **Scheduled events** (owner's request, Dec 29, 2026): also check for spacewalks, dockings, landings and other events due
   from noon to the end of tomorrow, by "Scheduled events" in `SOCIAL.md`. The script can't see them. Post them before they start.
   Don't use a story in `social_log.json` from the last 7 days (a new event or its result is allowed); log the one you use with
   `python3 scripts/story_post.py --log <slug>`. On Mondays the week-ahead post comes first. Nothing worth posting is a
   fine answer. Then look for "why it matters" posts (template 8, orbitall-why-it-matters skill): at most one news story a day
   and two launches a week, labeled "Extra: why it matters", placed after the other posts and logged as `why:<slug>`.
   For these only, a story logged in the last 7 days is allowed, but not one posted today.
   Leave them out without comment when there is no good one. Name the picture to attach for a story post (`images/social/`), as template 6 explains.
   **Facebook** (owner's request, Dec 30, 2026): every X and Bluesky post, every day, also gets a Facebook version with the same
   content, by template 9 in `SOCIAL.md`, right after it in the message. Log each as `fb:<slug>`. The manager is responsible for every
   Facebook post, start to finish: text, picture, posting order and what to change next. The owner does the pasting.
2. **Site check.** `python3 scripts/health_check.py` prints OK and CHECK lines. Then
   `gh run list -R Trox8842/orbitall --limit 10` for failed runs, and open the home page and one other page
   (a different one each day) with WebFetch to see that they load and look complete. WebFetch may show a copy that is a few hours
   old, so trust `launches.json` for how fresh the data is.
   If you use a browser instead, open `https://orbitallspace.com/?count=off` in it first, so Claude's visits aren't counted (see `README.md`).
3. **Task check.** List the scheduled tasks and compare them with the table. Flag one that is missing, turned off,
   failed, or whose last run is older than its schedule allows. Then look for its result, because a run can end
   "succeeded" without doing its job: new files in `news/`, `futures/` or `briefings/`, or a new line in `social_log.json`.

   | Task | When (Eastern) | Result to look for |
   |---|---|---|
   | OrbitAll morning news | daily 8:33 AM (ready about 9:00) | last run succeeded; new `news/` or `futures/` files on days with big news |
   | OrbitAll deep space news | Mon, Thu 2:38 PM | new `news/` files or `article_log.json` decisions |
   | OrbitAll Future of Space news | Tue, Fri 3:17 PM | new `futures/` files or `article_log.json` decisions |
   | OrbitAll daily mission briefings | daily 4:19 PM | updated `briefings/`, unless `briefing_queue.py` is empty |
   | OrbitAll story photos | Mon, Thu 5:23 PM | `photo` entries in new `news/` or `futures/` files and `photo.jpg` on the site (`scripts/photo_list.py --all`) |
   | OrbitAll story post, 9 AM | Mon, Wed, Thu 8:41 AM | a new line in `social_log.json` |
   | OrbitAll evening posts | daily 6:41 PM | last run succeeded; `launch:` lines in `social_log.json` on days with a result |
   | OrbitAll weekly newsletter draft | Sun 4:02 PM | last run succeeded |
   | OrbitAll monthly Google Search Console check | fires Mondays, works on the 1st Monday | last run succeeded |
   | OrbitAll Monday visitor report | Mon 5:11 PM, from Jan 11, 2027 | last run succeeded |

   One-time OrbitAll reminders may come and go. Ignore every task that isn't about OrbitAll.
4. **One message**: the posts first, then the check. Everything fine: one line, "All good: the site and every task are running."
   Otherwise the problems, most important first, each with what it means and the fix you suggest, ending with one
   question if a decision is needed. Don't list what is fine, and don't repeat a known problem in full: "still open: ...".

## Sundays: also the week in review

`python3 scripts/health_check.py --days 7` and `python3 scripts/article_inbox.py --report 7`. Add, in under 120 words:
stories, links and briefings added; articles waiting; topics with nothing new in 14 days; and **one** suggested improvement
drawn from what you saw, the one most likely to bring more views or subscribers. Open the links of 5 stories added this week, chosen at random, and check that each loads, matches its
summary, and isn't opinion or a repeat.

### Facebook reach review (Sundays, from Jan 3, 2027)

Owner's decision, Dec 29, 2026: the manager analyzes how far the Facebook posts reach and adjusts them.

1. **Get the numbers.** The manager can't see the Page. In the Sunday message ask for one or two screenshots: on the OrbitAll
   Page, **See dashboard** (or Professional dashboard), then **Insights**, last 28 days, plus the list of posts. Do the
   review in that session when he sends them. No numbers, no analysis: never guess them.
2. **Read, for each post:** viewers (Meta's newer name for reach), the share who are **not** followers, comments, shares,
   reactions and link clicks. For the Page: followers and the change. Then newsletter sign-ups and Facebook visits, if known.
3. **Compare like with like:** subject, picture type, question, length, day and time, link or no link. Work out interactions
   divided by viewers with code. With few viewers or under about 12 posts, call any pattern "too early to say".
4. **Change one thing at a time** for the next two weeks, say what and why, and check it at the next review. Good first tests:
   a real mission photo instead of an OrbitAll picture, then posting time, then the kind of question.
5. **Know the rules.** Once a month, look for changes on Meta's own pages (transparency.meta.com "ranking and content", the
   Facebook Help Center on links). Meta doesn't publish how much each signal counts, so report what the results
   show and never claim to know the algorithm.
6. **Never** use engagement bait ("like if you agree", "tag a friend"), clickbait, bought followers or paid boosts. Real questions
   are fine. Accuracy comes before reach.
7. **Report in under 80 words:** followers, best and weakest post, what we learned, the one change for next week.

## When the owner asks

"How is OrbitAll doing?" runs the site and task checks. "What should I post today?" runs only the noon posts.
