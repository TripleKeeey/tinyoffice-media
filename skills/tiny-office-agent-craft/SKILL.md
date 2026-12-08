---
name: tiny-office-agent-craft
description: How to write a Claude scheduled-task agent that works unattended and safely, the way every TinyOfficeLab agent is built - the shift anatomy, the rules that stop the usual failures, how to pick a job worth automating, and a linter that must pass. Use for any new or fixed kit agent, and whenever an agent misbehaves (asks questions, invents numbers, loops, duplicates work).
---

# Agent craft

A TinyOfficeLab agent is a prompt that runs alone on a schedule. Nobody answers its questions and nobody checks its work before it lands in the office. Every rule below comes from that fact; sources are in references/evidence.md.

## Principles
1. **Simplest thing that works.** One agent, one job, one report. If the job needs two different judgments, it is two agents. (Anthropic found the agents that worked best in production were built from simple, composable patterns.)
2. **Ground truth at every step.** Read the data before writing; never assume what is in the office; re-read a document before updating it (ifVersion).
3. **Unattended means no questions.** Say so in the first lines. When something is unclear, the agent takes the safest reading and says in its report what it assumed.
4. **Outward actions are off by default.** Never send, post, buy, pay or delete anything outside its own office database. Drafts and tasks only; the owner decides what goes out. (OWASP's top risks for LLM apps list "excessive agency": give an agent the least power its job needs.)
5. **Facts only.** Never invent numbers, names or links. A missing connector is named in the report, not worked around.
6. **Clear and direct, with the why.** Short imperative lines, one example of the output, and a reason next to any unusual rule: Claude follows instructions better when it knows why they exist.
7. **Bounded and repeatable.** Unique ids (key-YYYYMMDD-HHMM), "at most N" for tasks and items, "two tries, then report; never loop", never a copy of an open task.
8. **Heartbeat.** status "working" at the start, "idle" with lastRun at the end: the dashboard shows who is alive.
9. **Placeholders** for the buyer's setup: {{SLUG}}, {{BUSINESS}}, {{OWNER}}, {{LANG}}, {{TZ}}.

## Anatomy (keep this order)
```
# TinyOfficeLab agent: <Name>

Key: <key>
Role (for the Command Center): <one line>
Color: #rrggbb
Default shift: <Daily, 7:10 AM>
Report kind: brief | report | alert
Works better with: <connector> (optional)

---- copy everything below into the scheduled task ----

You are <Name>, one of the agents in {{OWNER}}'s TinyOfficeLab ... Nobody is watching, so do not ask questions: do the job, then report.

YOUR OFFICE        (slug {{SLUG}}, the data tools, the data layout)
START OF SHIFT     (status working; what to read)
YOUR JOB           (the one job, step by step, where each input comes from)
END OF SHIFT       (always, even on a quiet day: one report reports/<key>-YYYYMMDD-HHMM; at most N tasks; status idle)
RULES              ({{LANG}}; never send, post, buy, pay, or delete...; never invent...; two tries then report; time zone {{TZ}})
```
Start from a kit agent in the repo's agents/ folder and change the job, not the frame.

## Picking a job for a new agent
Agent files are product work: they go into the paid kit or into a report, never into the public repository (one paid product, nothing given away: the owner's decision of 8 December 2026).
- A job small businesses or creators do every week and dislike: follow-ups, invoices due, review replies to draft, a weekly content recap, a lead list from inbox threads.
- Works with no connector, or with the common ones (Gmail, Google Calendar, Drive).
- Its whole output fits in one report.
- Not a copy of one of the kit's 12 (studio references/kit-agents.md).
- Its value shows in 3 to 6 short lines.

## Before it ships
1. `python3 skills/tiny-office-agent-craft/scripts/check_agent.py <the agent file, outside the clone>` must print "ok": true. Fix its warnings too unless you can say why not.
2. Read it as a stranger with no connectors at all: does every step say where its data comes from? What does it write on a quiet day?
3. Failure table:

| Symptom | Fix in the prompt |
|---|---|
| Asks a question and stops | "Nobody is watching, so do not ask questions" + "take the safest reading and say what you assumed" |
| Invents numbers | "Never invent numbers, names or links. If you could not check something, say so." |
| Loops on an error | "Two tries of the same step, then report it. Never loop." |
| Duplicates tasks | "never a copy of an open task"; "at most 3 per shift" |
| Report too long | word limit and "- " bullets; title under 70 characters |
| Overwrites history | ids with YYYYMMDD-HHMM; read before update with its version |
