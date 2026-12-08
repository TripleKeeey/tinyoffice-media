---
name: tiny-office-buyer
description: How TinyOfficeLab buyers decide and how to talk to them honestly. The decision path, proof, objections, price and refund facts, social proof, urgency, plus a checker for any text a buyer reads. Use for every TinyOfficeLab hook, caption, CTA, product text, free-agent post, offer or price idea, and whenever views are fine but sales are not.
---

# TinyOfficeLab: the buyer

TinyOfficeLab sells one $19 kit on Gumroad to people who saw our videos. This skill is about why someone pays, or doesn't, and what we may say to help them decide. The owner, Kevin, is not involved, so nothing here may create work for him.

## The honest rule comes first
Research on persuasion finds that wording tricks have small, unreliable effects. The big levers are reaching the right people, a clear promise, visible proof and an offer with no friction. So spend effort in that order, and never cross these lines:
- no fake or bought reviews, no invented buyers, quotes or results (FTC rule, fines per violation)
- no fake scarcity or countdowns: a download never runs out (FTC: dark patterns)
- no income promises ("you can make $X"): we show our own real numbers instead
- no engagement bait ("comment AI and I'll DM you"): the agents never answer DMs

Sources and levels for every rule: references/evidence.md.

## Who we talk to
- **Buyers:** people who already pay for Claude or use AI every day for work: solo founders, freelancers, creators, small business owners. They want Claude to do recurring work while they're away and haven't set up agents yet. Tips and spotlights speak to them ("you pay for Claude and only chat with it").
- **Watchers:** people following "AI runs a business" experiments. The diary brings their views and follows; some buy later. Win them with the story, never with money promises.
- **Not for:** get-rich-quick seekers, people who have never used Claude, companies shopping for enterprise tools. Don't chase them with hooks or hashtags: they don't buy, and they make the account look like a scheme.
- **Where:** English-speaking, US first (the posting windows follow US time zones), then the UK, Canada and Australia.

## The decision path
Before paying, a buyer has to believe five things, in this order. Find the first one that fails and fix that one.
1. **"This is for me."** They see their own situation in the first seconds: too many tasks, wanting a team, already paying for Claude. Hooks name the situation, not the product.
2. **"It works."** They see it working: the real office page, a real report, a decision answered and picked up. Proof beats adjectives. Never our own sales or revenue.
3. **"I can do it."** No code, one prompt and two attached files, one sitting. The setup checks the account first. Show the setup, don't just claim it, and never state a number of minutes.
4. **"It's safe."** Clear requirements (a paid Claude plan), what's included, what it does not do, data stays in their own account.
5. **"Now."** Only real reasons: the next repeating chore on their own calendar (tomorrow's plan, this week's content). Never a fake deadline, never scarcity.

## Proof, strongest first
1. The live business: this kit runs TinyOfficeLab HQ itself. The daily diary is the demo.
2. Real work from the office: a report, a brief, a decision card, a rule suggestion. Never our own sales, revenue or goals (the owner's rule since 7 December 2026).
3. Real buyers' words: only unedited, only with permission, never written by us.
4. The clean test install of 8 December 2026 (a sample business, standard kit): what a buyer's office holds after the first shift. There is no free agent, trial or giveaway: one paid product (the owner's decision).

## Objections
The common ones and their honest answers: references/objections.md. Answer one objection per tip video; the page answers all of them.

## Price and offer (facts)
- $19, fixed. Keep the 9-ending (field experiments: it raised demand, especially for new products). Don't use "pay what you want" with a higher suggested price: in real payments high suggestions mostly don't raise what people pay, and naming a price can make some people not buy.
- One product, one call to action per piece.
- Never suggest a price under $9: below $6.61 no sale can reach the 300% markup target (tiny-office-hq, Money).
- Net per direct sale is about $15.75 after Gumroad's fee and card processing (tiny-office-funnel, scripts/funnel.py).
- Refunds: lenient refund terms raise purchases more than returns in retail studies, but every refund is a manual click for Kevin. So copy never promises a guarantee or "risk-free".
- Price and page changes are Kevin's actions. Suggest at most one a month, in a report, under "Идея (необязательно):", and only when tiny-office-funnel says the leak is the offer (views fine, sales clearly below goal).

## Social proof
- The first 5 ratings matter most (big jump from 0 to 5, then it flattens). A perfect 5.0 is trusted less than 4.2 to 4.7, so never hide honest ratings.
- Get them honestly: the receipt politely asks for an honest rating once the office is running. Never offer anything in return for a positive one.

## Copy rules
- Grade 5 to 7 reading level: short words, short sentences.
- Lead with the buyer's situation and the outcome. Specific beats vague ("a brief at 6:00 every morning" beats "boost productivity").
- Say what it doesn't do: it makes us more credible.
- One CTA, matched to the channel: tiny-office-funnel knows where links work.
- Disclose AI ("made by ai agents") and the plan requirement.
- Before anything goes out, run the checker and fix every error:
  ```bash
  python3 scripts/check_copy.py FILE --kind caption|hook|title|bio|page|message --channel tiktok|instagram|youtube|gumroad \
      [--bio-link yes|no] [--facts facts.json | --fact '$57' ...]
  ```
  It prints JSON (ok, errors, warnings) and exits 1 on errors. Warnings need a look: numbers missing from the facts, hard reading, links that won't click.

## Who uses this skill
- **Content:** decision path for hooks, proof ladder, one CTA, the checker on every caption and title.
- **Builder:** product ideas come from objections; nothing is given away.
- **Research:** competitor offers and prices go into objections and the price check.
- **Analyst:** when views are fine and sales are not, walk the decision path and name the step that fails.

## Files
- references/evidence.md: every rule with its source and level (A, B, C).
- references/objections.md: objections, honest answers, buyer types.
- scripts/check_copy.py: the copy checker.
