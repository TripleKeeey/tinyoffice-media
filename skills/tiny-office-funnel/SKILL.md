---
name: tiny-office-funnel
description: The TinyOfficeLab sales funnel from video view to Gumroad sale. Stages, where links work on each platform, what we can and can't measure, the math to the daily goal, and how to tell a real leak from noise. Use when writing a CTA, planning goals, reading the week's numbers, deciding what to fix next, or when sales don't match views.
---

# TinyOfficeLab: the funnel

One number matters: net dollars a day, with $100 as the floor. This skill turns that number into what each stage must deliver, finds the stage that leaks, and stops us from reacting to noise.

## Stages
1. **Reach:** views per post and channel (Buffer).
2. **Interest:** likes, shares, comments, follows (Buffer, when available).
3. **Click:** profile visit, then a tap on the link to Gumroad. We can't see this stage.
4. **Purchase:** a Gumroad sale (Gmail sale emails, logged by the Analyst).
5. **After:** ratings, refunds, repeat visits (only what the emails show).

We see the top and the bottom, not the middle. Never ask Kevin for app screenshots. Work with sales per 1,000 views, by week and by channel mix.

## Where the link works (checked December 2026, details in references/evidence.md)
| Channel | Clickable path to Gumroad | CTA to use |
|---|---|---|
| Instagram | up to 5 links in the bio, for every account; caption links don't click | "link in profile" |
| YouTube Shorts | Shorts descriptions and comments don't click; channel profile links do | "link on our channel page" |
| TikTok | Website field only with 1,000+ followers or a business account | "link in profile" only if settings/main.bioLinks.tiktok is true; otherwise a follow CTA |

So the video's last scene says "link in profile" on days that ask for a sale, and the TikTok copy switches to a follow CTA while TikTok has no link. If one video can't fit all channels, render a second version for the odd one out (tiny-office-studio). Never put a URL in a TikTok or Instagram caption or a Shorts description: it won't click.

## The math
Run the script; never estimate in your head.
```bash
python3 scripts/funnel.py net   --price 19                    # net per sale: 15.75 direct, 13.30 via Discover
python3 scripts/funnel.py need  --goal 100 --price 19 --views 20000
python3 scripts/funnel.py check --views 42000 --sales 3 --days 7 --goal 100 --price 19
python3 scripts/funnel.py margin --price 19 --sales 40 --days 7 --fixed-month 100
```
- `margin`: the business math. Revenue, fees, the plan's share, profit, margin and markup against the 300% target (a 75% margin), the sales the target needs, and the lowest price that can still reach it ($6.61 at a 300% target).
- `need`: sales a day for the goal (about 6.35 at $19), and the sales per 1,000 views the goal needs at today's traffic. Without --views it prints a table for 1,000 to 250,000 views a day.
- `check`: our sales per 1,000 views with a 95% range, what the goal needs, the chance of so few sales if we were on goal, and a verdict:
  - **below goal: clear** → find the leaking stage (next section)
  - **below goal: not clear yet** or **on track: not certain yet** → change nothing big; collect another week
  - **above goal: clear** → keep what works; get more views

## Find the leak
Go top-down and stop at the first failing stage.
1. **No reach.** Median views per post is low for 7 days → a content problem (hooks, formats, posting): tiny-office-studio. Not an offer problem.
2. **Broken path.** Before blaming the offer, check the path: is the Gumroad page up and showing $19 (WebFetch settings/main.gumroadUrl)? Is the link in each profile? Does each CTA match its channel's row above?
3. **Interest without intent.** Views and likes are fine but sales are clearly below goal → we attract viewers who aren't buyers. Shift hooks toward the buyer's situation (tiny-office-buyer: decision path, B1 and B2).
4. **Visits without sales.** Path fine, audience fine, still clearly below goal over 2 weeks → the offer or the page. Walk the decision path in tiny-office-buyer and propose one page or price change to Kevin as an optional idea, no more than one a month.

## Attribution, honestly
- If a sale email shows a referrer or source, log it in the sale's label.
- Otherwise a sale "near" a post means within 72 hours. That's a hint, not proof.
- One viral video is an outlier. Copy what transfers (the hook type, the topic), not the luck.

## Decision rules
- One change at a time, kept for at least 7 days, judged by medians and funnel.py, not by a single day.
- Write every change into the report ("изменили: ..., с даты ...") so the Analyst can compare before and after.

## Files
- scripts/funnel.py: fees, goal math, the verdict and the margin math (standard library, JSON out).
- references/evidence.md: sources for every fact above.
