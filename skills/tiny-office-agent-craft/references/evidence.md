# Evidence for agent craft

| Rule | Grade | What the source says | Source |
|---|---|---|---|
| Simple, composable agents; one job each | A | Working with dozens of teams, Anthropic found the most successful agent builds used simple, composable patterns, not complex frameworks; start with the simplest solution and add complexity only when it pays. | anthropic.com/engineering/building-effective-agents (Dec 2024) |
| Ground truth from the environment at each step | A | Agents should get ground truth from tool results at each step to judge progress; stopping conditions keep them in control. | same |
| Least power for the job; no outward actions without approval | A | OWASP Top 10 for LLM Applications (2025), LLM06 Excessive Agency: limit an agent's functions, permissions and autonomy; require human approval for high-impact actions. | genai.owasp.org/llm-top-10 |
| Clear, direct instructions with the reason; one example | A | Anthropic's prompting guidance: be clear and direct, give context and the purpose behind instructions, and use examples to show the format you want. | docs.claude.com, prompt engineering overview |
| Never ask questions when unattended; bounded retries; unique ids | C | Our own runs: the failures we saw and fixed while building TinyOfficeLab HQ (agents stopping to ask, retrying forever, overwriting reports). | practice, 2026-12 |
