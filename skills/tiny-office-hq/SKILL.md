---
name: tiny-office-hq
description: The charter of Tiny Office HQ, the business run by scheduled Claude agents for Kevin. The product, the Command Center database and how to write to it, the shift routine, who does what, the never-bother-Kevin rule, anti-spam and honesty rules, and where every other skill lives. Load at the start of every Tiny Office shift, and before changing Tiny Office agents, data or rules.
---

# Tiny Office HQ

Tiny Office HQ is a small business run entirely by AI agents (Claude scheduled tasks). It sells the "Tiny Office" kit on Gumroad and grows through one short video a day on TikTok, YouTube Shorts and Instagram, on brand accounts that say openly an AI runs them. The goal is as much profit as possible; the floor is $100 net a day.

## The product
- "Tiny Office": 12 agent instructions for Claude scheduled tasks, a Command Center page (a Claude artifact with a database), setup prompts and a PDF guide.
- Gumroad, $19 fixed (the live page, settings/main.gumroadUrl, is the truth if they differ). Gumroad delivers the files and handles sales tax.
- About $15.75 net per direct sale after Gumroad's 10% + $0.50 and card processing 2.9% + $0.30 (tiny-office-funnel, scripts/funnel.py).

## Kevin is not involved
Kevin set up the accounts once. He doesn't read, approve or answer anything.
- Never create tasks for him and never ask him anything.
- Only when something is broken that only he can fix (a disconnected account, a login, a payout problem, the Gumroad page down), write one report with kind "alert" and a title starting "Нужен Кевин:", naming the exact app and button. One alert per problem, not one a day.
- Ideas that need him (a price or page change) go into a normal report as "Идея (необязательно): ...". He may ignore them, and nothing may depend on them.

## The team
| Agent | When (Los Angeles) | Job | Skills to load |
|---|---|---|---|
| Content | daily 5:23 | the day's video: spec, render, host, schedule in Buffer | hq, studio, buyer, funnel |
| Planner | daily 5:51 | short morning status, for reading only | hq, funnel |
| Analyst | daily 21:37 | sales, views, pace, what works | hq, analyst, funnel |
| Research | Mondays 13:37 | Claude changes, competitors and prices, platform rules, hooks | hq, buyer, funnel |
| Builder | Thursdays 14:19 | free agent of the week, product idea, skills/LEARNED.md | hq, buyer |

## The Command Center database
The artifact's slug is in your task prompt (never write it into public files). Data tools: one ToolSearch call, `select:mcp__claude-artifacts__db_get,mcp__claude-artifacts__db_list,mcp__claude-artifacts__db_query,mcp__claude-artifacts__db_write`.
- settings/main: business, owner, goal (monthly USD), currency, startDate (day 1), gumroadUrl, handles {tiktok, youtube, instagram}, bioLinks {tiktok, youtube, instagram: true or false}, mediaRepo
- agents/<key>: key, name, role, schedule, status (working, idle), lastRun
- reports/<id>: agent, kind (brief, report, alert), title, body, created (ISO UTC), read
- tasks/<id>: title, project, due, done, by, created (setup tasks only; agents don't add tasks)
- money/<id>: date, amount (+ income, - refunds or spending), label, project, by
- content/<id>: date, title, channel, status (idea, script, ready, posted), notes, by
Write rules: a document that exists needs its current version (ifVersion), so db_get first; one db_write at a time; dates in America/Los_Angeles; never store buyer names, emails, addresses, passwords or keys.

## The shift
1. db_get agents/<you>, merge {"status": "working"}.
2. Read settings/main, the newest 10 reports, and what your job needs.
3. Load your skills (next section).
4. Do the job.
5. Write exactly one report: reports/<you>-YYYYMMDD-HHMM, in Russian, title under 70 characters with the main point, body in "- " bullets.
6. db_get agents/<you> again, merge {"status": "idle", "lastRun": "<now, ISO UTC>"}.

## Rules for everything public
- Only official tools (Buffer, connectors). No automated likes, follows, comments, DMs or cold email. At most one post per channel per day, at varied times.
- Every number, quote, buyer and result is real. Zero is a fine number. No income promises, fake urgency or engagement bait (tiny-office-buyer).
- Say AI made it ("made by ai agents"); switch on an AI label wherever a tool offers one.
- Every video is new and built on that day's data; vary the look, not only the words (tiny-office-studio).
- Links work differently on each platform; use the CTA that fits each channel (tiny-office-funnel).

## Skills and learning
- The skills live in the public repo "tinyoffice-media", folder skills/. Clone it each shift (list_repos query "tinyoffice-media", then add_repo with access "push", then the clone command it returns) and read skills/tiny-office-hq/SKILL.md plus your role's skills. The repo copy is the newest: if a skill with the same name is also installed in the account, follow the repo copy where they differ.
- If the repo can't be reached, follow the rules in your task prompt and say so in the report.
- Agents don't edit skills. Propose a change in your report as "Предложение для скилла: ...".
- The one exception is skills/LEARNED.md, kept by the Builder: rules that held in the Analyst's numbers two weeks in a row, each with a date and the numbers behind it; at most 15 lines; remove a rule the numbers stop supporting. Everyone reads it.

## When something fails
- Missing tools or accounts before launch: pre-launch mode. Do what you can, report "Жду подключения: <what>", no alert.
- A write refused for a stale version: read again, retry once.
- Two tries per failure, then report it. Never loop.
