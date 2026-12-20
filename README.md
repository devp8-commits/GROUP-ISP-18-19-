# FinValue website

Live site: https://devp8-commits.github.io/GROUP-ISP-18-19-/

This branch only holds the website (index.html and the sample case CSVs). Project code is on `main`.
Edit `CONFIG` at the bottom of index.html to set the Supabase URL and anon key.

## AI agent (Claude)

FinValue uses Claude, through the server function `api/agent.js`, for four jobs:
reading the annual reports' statement pages, checking every extracted figure, writing the reasons for the suggested weights, the fairness review, and the assistant chat.
The API key lives only on the server; the page never sees it. Only signed-in users can call the agent (40 calls per 10 minutes each).

Every AI step falls back to the existing rule-based result, so the site keeps working when the agent is offline, the key is missing, or the credits run out
(the page then shows "rule-based (AI offline)" and stops calling the agent for that session).
A figure from the AI is used only if its number is printed on the page and line the AI cites; anything else is dropped. The valuer still checks every figure and approves the weights.

### Set up (once)
1. Get a Claude API key at https://console.anthropic.com (Settings → API keys). Set a monthly spend limit there (Settings → Limits) so the bill can't surprise you.
2. Import this repo in Vercel (branch `redesign`, no build command, output = repo root).
3. Vercel → Project → Settings → Environment Variables: add `ANTHROPIC_API_KEY`. Optional: `FINVALUE_MODEL` (default `claude-sonnet-5-5`), `FINVALUE_CHAT_MODEL` (default `claude-haiku-5-5`), `ALLOWED_ORIGINS`.
4. Redeploy. Open `https://<your-project>.vercel.app/api/agent`: it should say `"configured":true`.
5. Using the site from GitHub Pages instead of Vercel? Set `agentUrl` in `CONFIG` (index.html) to `https://<your-project>.vercel.app/api/agent`.

When credits run out, top up in the Anthropic Console; the AI comes back on the next page load, nothing to redeploy.
