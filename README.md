# FinValue website

Live site: https://devp8-commits.github.io/GROUP-ISP-18-19-/

This branch only holds the website (index.html and the sample case CSVs). Project code is on `main`.
Edit `CONFIG` at the bottom of index.html to set the Supabase URL and anon key.

## AI agent (Google Gemini free tier, or Claude)

FinValue uses an AI model, through the server function `api/agent.js`, to read the annual reports' statement pages, check every extracted figure,
write the reasons for the suggested weights, write the fairness review, and answer questions in the assistant chat.
The API key lives only on the server; the page never sees it. Only signed-in users can call the agent (40 calls per 10 minutes each).

Every AI step falls back to the existing rule-based result, so the site keeps working when the agent is offline, the key is missing,
the free daily quota is used up, or paid credits run out (the page then shows "rule-based (AI offline)" and stops calling the agent for that session).
A figure from the AI is used only if its number is printed on the page and line the AI cites; anything else is dropped. The valuer still checks every figure and approves the weights.

### Set up with Gemini (free)
1. Go to https://aistudio.google.com, sign in with a Google account, click **Get API key** → **Create API key**, and copy it. No card needed.
   Free tier: Google may use what you send to improve its products, so use public reports and demo cases, not confidential client data.
2. Import this repo in Vercel (framework preset **Other**, no build command), production branch `redesign`.
3. Vercel → Project → Settings → Environment Variables: add `GEMINI_API_KEY` = your key (Production and Preview). Redeploy.
4. Open `https://<your-project>.vercel.app/api/agent`: it should say `"configured":true,"provider":"Gemini"`.
5. Using the site from GitHub Pages instead of Vercel? Set `agentUrl` in `CONFIG` (index.html) to `https://<your-project>.vercel.app/api/agent`.

The free quota resets daily (midnight Pacific time); until then FinValue runs rule-based. Default model `gemini-3.8-flash` (falls back to `gemini-2.5-flash`); change with `FINVALUE_MODEL`.

### Add Groq as a free backup
1. Go to https://console.groq.com, sign in, open **API Keys** → **Create API Key**, and copy it. No card needed.
2. Vercel → Settings → Environment Variables: add `GROQ_API_KEY`. Redeploy.
3. `/api/agent` should now show `"backups":["Groq"]`.

If Gemini is busy, down or out of its daily free quota, the agent asks Groq instead (model `openai/gpt-oss-120b`, falling back to `llama-3.3-70b-versatile`; change with `GROQ_MODEL`).
Groq's free tier allows only a few thousand tokens a minute, so it gets a shorter version of long report pages and may read fewer figures than Gemini.
Order tried: Gemini → Claude → Groq, skipping any without a key (`AI_PROVIDER` picks which goes first). Only when every one fails does FinValue fall back to its rule-based results.

### Switch to Claude later (paid)
Add `ANTHROPIC_API_KEY` from https://console.anthropic.com (add credits and set a spend limit there) and set `AI_PROVIDER=claude`, then redeploy.
Defaults: `claude-sonnet-5-5` for reading and reviews, `claude-haiku-5-5` for chat.
