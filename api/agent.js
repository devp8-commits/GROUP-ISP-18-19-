/* FinValue AI agent: the only place the AI API key lives. Works with Google Gemini (free tier) or Claude.
   The page calls POST /api/agent with the signed-in user's Supabase token; this function checks the token,
   limits how often each user can call it, asks the AI, and returns structured JSON.

   Vercel → Project → Settings → Environment Variables (set at least one key; every key set becomes a backup for the one before):
     GEMINI_API_KEY      Google Gemini key from aistudio.google.com (free tier)            - tried first
     ANTHROPIC_API_KEY   Claude key from console.anthropic.com (paid)                       - tried next
     GROQ_API_KEY        Groq key from console.groq.com (free tier, smaller limits)         - tried after Claude (the name GROQ_API also works)
     OPENROUTER_API_KEY  OpenRouter key from openrouter.ai (free models available)          - last backup, tried after Groq
     AI_PROVIDER         (optional) "gemini", "claude", "groq" or "openrouter": which one to try first
     FINVALUE_MODEL / FINVALUE_CHAT_MODEL   (optional) model of the first provider (defaults below)
     GROQ_MODEL          (optional) Groq model, default openai/gpt-oss-120b
     OPENROUTER_MODEL    (optional) OpenRouter model, default openrouter/free
     ALLOWED_ORIGINS     (optional) extra sites allowed to call this, comma-separated (the Vercel site itself is always allowed)
     SUPABASE_URL, SUPABASE_ANON_KEY (optional) default to the project in index.html

   Tasks: read (figures from annual-report statement pages + checks), reasons (why each method gets its weight),
          fairness (AI fairness review), chat (assistant). */

const SUPABASE_URL = process.env.SUPABASE_URL || "https://xbrtxspsyzhjjrldkcrv.supabase.co";
const SUPABASE_ANON_KEY = process.env.SUPABASE_ANON_KEY || "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InhicnR4c3BzeXpoampybGRrY3J2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTc1Nzc3MDYsImV4cCI6MjExMzE1MzcwNn0.xLpW7PGyedGaf88UUl5THct4edHDg3ntpBgFsdCFDuo";
/* providers in the order they are tried; one that has no key is skipped */
const P = {
  gemini: { name: "Gemini", key: () => process.env.GEMINI_API_KEY, main: "gemini-3.8-flash", chat: "gemini-3.8-flash" },
  gemini2: { name: "Gemini (backup key)", key: () => process.env.GEMINI_API_KEY_BACKUP, main: "gemini-3.8-flash", chat: "gemini-3.8-flash" },
  gemini3: { name: "Gemini (second backup key)", key: () => process.env.GEMINI_API_KEY_BACKUP2, main: "gemini-3.8-flash", chat: "gemini-3.8-flash" },
  gemini4: { name: "Gemini (third backup key)", key: () => process.env.GEMINI_API_KEY_BACKUP3, main: "gemini-3.8-flash", chat: "gemini-3.8-flash" },
  gemini5: { name: "Gemini (fourth backup key)", key: () => process.env.GEMINI_API_KEY_BACKUP4, main: "gemini-3.8-flash", chat: "gemini-3.8-flash" },
  claude: { name: "Claude", key: () => process.env.ANTHROPIC_API_KEY, main: "claude-sonnet-5-5", chat: "claude-haiku-5-5" },
  groq:   { name: "Groq",   key: () => process.env.GROQ_API_KEY || process.env.GROQ_API, main: process.env.GROQ_MODEL || "openai/gpt-oss-120b", chat: process.env.GROQ_MODEL || "openai/gpt-oss-120b" },
  groq2: { name: "Groq (backup key)", key: () => process.env.GROQ_API_KEY_BACKUP, main: process.env.GROQ_MODEL || "openai/gpt-oss-120b", chat: process.env.GROQ_MODEL || "openai/gpt-oss-120b" },
  groq3: { name: "Groq (second backup key)", key: () => process.env.GROQ_API_KEY_BACKUP2, main: process.env.GROQ_MODEL || "openai/gpt-oss-120b", chat: process.env.GROQ_MODEL || "openai/gpt-oss-120b" },
  groq4: { name: "Groq (third backup key)", key: () => process.env.GROQ_API_KEY_BACKUP3, main: process.env.GROQ_MODEL || "openai/gpt-oss-120b", chat: process.env.GROQ_MODEL || "openai/gpt-oss-120b" },
  openrouter: { name: "OpenRouter", key: () => process.env.OPENROUTER_API_KEY, main: process.env.OPENROUTER_MODEL || "openrouter/free", chat: process.env.OPENROUTER_MODEL || "openrouter/free" },
  openrouter4: { name: "OpenRouter (third backup key)", key: () => process.env.OPENROUTER_API_KEY_BACKUP3, main: process.env.OPENROUTER_MODEL || "openrouter/free", chat: process.env.OPENROUTER_MODEL || "openrouter/free" },
  openrouter2: { name: "OpenRouter (backup key)", key: () => process.env.OPENROUTER_API_KEY_BACKUP, main: process.env.OPENROUTER_MODEL || "openrouter/free", chat: process.env.OPENROUTER_MODEL || "openrouter/free" },
  openrouter3: { name: "OpenRouter (second backup key)", key: () => process.env.OPENROUTER_API_KEY_BACKUP2, main: process.env.OPENROUTER_MODEL || "openrouter/free", chat: process.env.OPENROUTER_MODEL || "openrouter/free" }
};
const CHAIN = () => { const first = String(process.env.AI_PROVIDER || "").toLowerCase();
  return [...new Set([first, "gemini", "gemini2", "gemini3", "gemini4", "gemini5", "claude", "groq", "groq2", "groq3", "groq4", "openrouter", "openrouter2", "openrouter3", "openrouter4"])].filter(k => P[k] && P[k].key()); };
/* only the first provider in the chain takes FINVALUE_MODEL; Groq and OpenRouter always use their own model setting */
const modelFor = (k, kind, isFirst) => isFirst && !["groq", "groq2", "groq3", "groq4", "openrouter", "openrouter2", "openrouter3", "openrouter4"].includes(k) && process.env[kind === "chat" ? "FINVALUE_CHAT_MODEL" : "FINVALUE_MODEL"] || P[k][kind];
const GEMINI_FALLBACK = "gemini-3.6-flash";   /* used if the default model isn't available to the key, or its daily quota is used up (2.5 models now return 404) */
const GEMINI_LITE = "gemini-3.5-flash-lite";   /* last Gemini try: a lighter model with a larger free daily quota */
const GROQ_FALLBACK = "llama-3.3-70b-versatile";
const GROQ_MAX_CHARS = 14000;                  /* Groq's free tier allows ~8k tokens a minute, so it gets a shorter prompt */
const ORIGINS = ["https://devp8-commits.github.io", "https://raw.githack.com", "http://localhost:3000", "http://localhost:8000",
  ...String(process.env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean)];
const LIMIT = { calls: 40, windowMs: 10 * 60 * 1000 };   /* per user, per server instance */
const MAX_BODY = 400000;                                   /* characters */

const SECTORS = ["Oil refining & petrochemicals", "Oil & gas exploration", "Metals: aluminium, zinc, copper", "Steel", "Mining: iron ore, coal", "Power generation", "Telecom", "Retail", "Cement", "IT services", "FMCG", "Pharmaceuticals", "Specialty chemicals", "Plastics & pipes", "Two-wheelers", "Automobiles", "Electrical & power equipment", "Solar & wind equipment", "Auto components", "Construction & engineering", "Consumer durables & electricals", "Hotels", "Hospitals", "Real estate", "Fertilisers & agrochemicals", "Textiles", "Gas distribution", "Defence",
  "Other"];
const NUM = { type: ["number", "null"] };
const FIG = { type: "object", properties: { cur: NUM, prev: NUM, page: { type: ["integer", "null"] }, line: { type: "string", description: "the printed line, copied exactly from the page text" } }, required: ["cur", "prev", "page", "line"] };
const FIG_KEYS = {
  equity: "Total equity (share capital + other equity) from the balance sheet",
  cap: "Equity share capital from the balance sheet",
  pat: "Profit for the year (total, before other comprehensive income)",
  pbt: "Profit before tax",
  pbtx: "Profit before exceptional items and tax (null if the statement has no exceptional items)",
  fin: "Finance costs", dep: "Depreciation and amortisation expense", oi: "Other income",
  cash: "Cash and cash equivalents (balance sheet)", eps: "Basic earnings per equity share (in rupees, not scaled)"
};

const TOOLS = {
  read: { name: "report_figures", description: "Return the figures read from the financial statements, and any problems found.",
    input_schema: { type: "object", required: ["basis", "unit", "company_name", "face_value", "sector", "figures", "borrowings", "issues"], properties: {
      basis: { type: "string", enum: ["standalone", "consolidated", "not found"] },
      unit: { type: "string", enum: ["crore", "lakh", "million", "thousand", "rupees"], description: "the unit the statement's amounts are printed in" },
      company_name: { type: "string" }, face_value: { ...NUM, description: "face (nominal) value of one equity share in rupees" },
      sector: { type: "string", enum: SECTORS, description: "the main business in these statements" },
      figures: { type: "object", required: Object.keys(FIG_KEYS), properties: Object.fromEntries(Object.entries(FIG_KEYS).map(([k, d]) => [k, { ...FIG, description: d }])) },
      borrowings: { type: "array", description: "every borrowings line on the balance sheet (non-current and current), excluding lease liabilities", items: FIG },
      issues: { type: "array", items: { type: "object", required: ["figure", "severity", "note"], properties: {
        figure: { type: "string" }, severity: { type: "string", enum: ["error", "warning", "info"] }, note: { type: "string" } } } } } } },
  reasons: { name: "weight_reasons", description: "Give the reason for each method's suggested weight, for both companies.",
    input_schema: { type: "object", required: ["a", "b"], properties: Object.fromEntries(["a", "b"].map(co => [co, { type: "object", required: ["MP", "CCM", "DCF", "ECV", "NAV"],
      properties: Object.fromEntries(["MP", "CCM", "DCF", "ECV", "NAV"].map(m => [m, { type: "string" }])) }])) } },
  weights: { name: "suggest_weights", description: "Suggest one weight per valuation method, used for both companies, with the reasoning.",
    input_schema: { type: "object", required: ["weights", "confidence", "summary", "a", "b"], properties: {
      weights: { type: "object", required: ["MP", "CCM", "DCF", "ECV", "NAV"], description: "percent, multiples of 5, total exactly 100",
        properties: Object.fromEntries(["MP", "CCM", "DCF", "ECV", "NAV"].map(m => [m, { type: "integer" }])) },
      confidence: { type: "string", enum: ["High", "Medium", "Low"] },
      summary: { type: "string", description: "1 or 2 sentences: the main judgement behind the weights" },
      ...Object.fromEntries(["a", "b"].map(co => [co, { type: "object", description: `reasoning for company ${co}`, required: ["MP", "CCM", "DCF", "ECV", "NAV"],
        properties: Object.fromEntries(["MP", "CCM", "DCF", "ECV", "NAV"].map(m => [m, { type: "string" }])) }])) } } },
  review: { name: "review_inputs", description: "Review a merger valuation case's inputs and list what the valuer should check.",
    input_schema: { type: "object", required: ["summary", "points"], properties: { summary: { type: "string", description: "1 or 2 sentences" },
      points: { type: "array", description: "0 to 5 points, most important first", items: { type: "object", required: ["title", "severity", "detail", "action"], properties: {
        title: { type: "string" }, severity: { type: "string", enum: ["high", "normal"] }, detail: { type: "string" }, action: { type: "string" } } } } } } },
  board: { name: "board_summary", description: "Write the Board's summary of a merger share exchange ratio and explain what moves it.",
    input_schema: { type: "object", required: ["summary", "drivers"], properties: { summary: { type: "string", description: "120 to 180 words in 3 short paragraphs separated by a blank line" }, drivers: { type: "string", description: "2 to 3 sentences" } } } },
  sector: { name: "company_sector", description: "Say which sector an Indian company's main business is in.",
    input_schema: { type: "object", required: ["sector", "confidence"], properties: { sector: { type: "string", enum: SECTORS }, confidence: { type: "string", enum: ["High", "Medium", "Low"] } } } },
  listing: { name: "pick_listing", description: "Pick which exchange listing (if any) is this company's equity share.",
    input_schema: { type: "object", required: ["isin", "confidence", "reason"], properties: {
      isin: { type: "string", description: "the ISIN of one candidate exactly as given, or empty string if none is this company" },
      confidence: { type: "string", enum: ["High", "Medium", "Low"] },
      reason: { type: "string", description: "one short sentence" } } } },
  fairness: { name: "fairness_review", description: "Return the fairness review of the share exchange ratio.",
    input_schema: { type: "object", required: ["verdict", "confidence", "summary", "points"], properties: {
      verdict: { type: "string", enum: ["Fair", "Review", "Not fair"] }, confidence: { type: "string", enum: ["High", "Medium", "Low"] },
      summary: { type: "string", description: "2 to 4 sentences" },
      points: { type: "array", items: { type: "object", required: ["title", "ok", "detail"], properties: { title: { type: "string" }, ok: { type: "boolean" }, detail: { type: "string" } } } } } } }
};

const SYSTEM = {
  read: `You read Indian company annual reports (Ind AS financial statements) for a merger share-exchange-ratio tool used by a Registered Valuer.
You get the text of some pages; each page starts with "=== PAGE n ===". Lines are as extracted from the PDF.
Rules:
- Use the STANDALONE statements if they are among the pages; use consolidated only if no standalone statements are given. Never mix the two.
- Report every amount exactly as printed on the line (same unit as the statement, no rounding, no conversion); brackets mean negative. "cur" is the current-year column, "prev" the previous-year column.
- "line" must be copied exactly from the page text and "page" must be the page it is on. If a figure is not on the pages, give cur null, page null and line "".
- Note numbers (e.g. "21", "6A", "3 & 5") are not amounts. Dates and years are not amounts.
- EPS is in rupees per share as printed. Face value may be printed as "face value ₹10 each" or "nominal value per share ₹10".
- You may get figures found by a rule-based reader; treat them only as hints and say in issues where you disagree.
- In issues, check: total equity = share capital + other equity; profit before tax − total tax = profit for the year (explain discontinued operations or associates if not); profit ÷ EPS ≈ equity shares outstanding (share capital ÷ face value); the unit is consistent; anything unusual (exceptional items, a demerger, losses, very large other income). Keep each note to one sentence.`,
  reasons: `You assist a Registered Valuer in India who is fixing method weights for a merger share exchange ratio (methods: MP market price/VWAP, CCM comparable companies EV/EBITDA, DCF, ECV earnings capitalisation, NAV net asset value).
For each company and method, write ONE sentence (max 35 words) explaining why the suggested weight fits this company: listing and trading frequency, profitability, asset-heaviness, holding company, data quality, closeness to precedents. If the weight is 0 say why the method is not adopted. If the method has no value, say so. Plain English, no hedging, no invented facts: use only what the case data says.`,
  weights: `You assist a Registered Valuer in India who is fixing method weights for a merger share exchange ratio (methods: MP market price/VWAP, CCM comparable companies EV/EBITDA, DCF, ECV earnings capitalisation, NAV net asset value). You suggest; the valuer decides.
You get each company's facts, the value per share under each method, and weights worked out by fixed rules with what drove them. Judge how reliable each method is for THESE two companies and suggest weights.
Hard rules:
- One weight per method, the same for both companies, so the ratio compares like with like. Multiples of 5. Total exactly 100.
- Weight only the methods listed in "methods_allowed"; every other method is 0.
- No weight may differ from the rule-based weight by more than 20 points. Differ from the rules only for a reason in the case data; agreeing with them is fine.
- Judge the evidence, not the outcome: never pick weights because they favour one company or move the ratio.
What matters: how heavily the shares trade; whether profit is stable, volatile or includes one-off items; whether the DCF rests on management projections or on one year's figures; how many peers there are, whether they are really in the same business and how far their multiples spread; whether a method's value is far away from the others (a sign its inputs need care); holding or financial companies; return on equity against the capitalisation rate.
For each company and method write 2 to 3 short sentences (max 60 words): why the weight is that size for this company, quoting the figures that matter, and what limits the method here. If the weight is 0, say why. If it differs from the rule-based weight, say what moved it. Plain English. Use only the case data; never invent facts, laws or numbers.`,
  review: `You review the inputs of an Indian merger valuation case for a Registered Valuer, before the weights are approved. Look for figures that can't be right or need explaining.
Test in particular: shares used against profit ÷ EPS (a large gap means a misread figure, and every value per share is wrong by that factor); more than about 300% of shares traded in 240 days (usually a wrong share count); one method's value far from the others for the same company; peers that aren't in the same business or whose multiples spread widely; profit after tax above profit before tax; prices that end well before the valuation date; negative or tiny EBITDA; different bases or dates for the two companies.
Rules: use only the case data and quote the figures. Do the arithmetic before you claim something. Severity "high" only if the ratio could be materially wrong. "action" says exactly what to look at or correct. Don't repeat a point, don't pad: if nothing looks wrong, say so and give no points. Never suggest a ratio or say the case is approved. Plain English, each detail under 45 words.`,
  board: `You help a Registered Valuer in India explain a merger share exchange ratio to company directors who aren't valuers.
"summary": paragraph 1, the ratio in plain words (who gives and who gets what) and the relative values behind it; paragraph 2, which methods carried the most weight and how far the ratio moves under the other weightings; paragraph 3, what the Board should ask about: the checks to explain and any concern in the fairness review. State problems plainly; don't reassure.
"drivers": which one or two values move the ratio most, in which direction, and what that means for how carefully they should be checked.
Rules: use only numbers given in the data, copied exactly; do no arithmetic of your own and cite no laws or sections. Don't recommend approving or rejecting, and don't call the ratio fair. Plain English, short sentences, no headings or bullets.`,
  sector: `You classify Indian companies by main business. Choose one sector from the list. Answer confidence "High" only if you clearly know this exact company or its name states its business. If you don't know the company, it is a holding company, a bank or lender, or no listed sector fits, answer "Other". Never guess.`,
  fairness: `You review a share exchange ratio computed for an Indian merger, as an assistant to a Registered Valuer. This is NOT the statutory fairness opinion (that comes from a SEBI-registered merchant banker).
Judge from the case data only: arithmetic, consistency of dates/currency/methods between the two companies, whether the approved weights are reasonable for each company's facts, the spread of method values, where the ratio sits in the scenario range, the published ratio if any, and anything the valuer should double-check.
Give 3 to 6 points, each with a short title, ok true/false, and one or two sentences of detail. Verdict "Fair" only if nothing material needs review.`,
  listing: `You match an Indian company (from its annual report) to its equity share listing on NSE/BSE so its share prices can be fetched for a VWAP.
You get the company's name, CIN and any ISIN printed in its report, and a list of candidate listings (ISIN, symbol, exchange short name). Exchange short names are abbreviated and cut at about 25 characters ("CG POWER AND IND SOL LTD" = CG Power and Industrial Solutions Limited; "TATA CONSULTANCY SERV LT" = Tata Consultancy Services Limited).
Rules:
- Answer with the ISIN of ONE candidate, copied exactly, only if it is clearly the same company. Never invent or alter an ISIN.
- A company and its subsidiary, parent or a similarly named group company are different companies: answer "" for those.
- A CIN starting with "U" means the company is unlisted: answer "" unless a candidate is unmistakably the same name.
- If two candidates could both be it, answer "" with confidence Low.`,
  chat: `You are the FinValue assistant inside a merger valuation workspace used by a Registered Valuer in India. Answer questions about the current case using the case data given, and general questions on Indian merger valuation (Companies Act 2013 s.230-232, Valuation Rules 2017, SEBI ICDR VWAP, ICAI Valuation Standards).
Be short and concrete (under 150 words unless asked for more). Show arithmetic when you use numbers. If the case data doesn't contain something, say so rather than guessing. You assist the valuer: you never approve weights or sign off, and you are not giving a fairness opinion or financial advice.`
};

const seen = new Map(), calls = new Map();
const { AsyncLocalStorage } = require("node:async_hooks");
const TR = new AsyncLocalStorage();   /* timings of this request's outside calls, returned as _t so slow answers can be diagnosed */
const timed = async (label, p) => { const t = Date.now(), TRACE = TR.getStore(); try { const r = await p; TRACE?.push(`${label} ${r.status} ${Date.now() - t}ms`); return r; } catch (e) { TRACE?.push(`${label} ERR ${Date.now() - t}ms`); throw e; } };

function cors(req, res) {
  const o = req.headers.origin || "", host = req.headers.host || "";
  const ok = !o || ORIGINS.includes(o) || /^https:\/\/[a-z0-9-]+\.vercel\.app$/i.test(o) || o === `https://${host}`;
  if (o && ok) { res.setHeader("Access-Control-Allow-Origin", o); res.setHeader("Vary", "Origin"); }
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "authorization, content-type");
  res.setHeader("Cache-Control", "no-store");
  return ok;
}
const send = (res, code, obj) => { res.statusCode = code; res.setHeader("Content-Type", "application/json"); res.end(JSON.stringify(obj)); };

async function userOf(token) {
  if (!token) return null;
  const hit = seen.get(token); if (hit && hit.until > Date.now()) return hit.id;
  const r = await timed("auth", fetch(`${SUPABASE_URL}/auth/v1/user`, { headers: { apikey: SUPABASE_ANON_KEY, Authorization: `Bearer ${token}` } }));
  if (!r.ok) return null;
  const u = await r.json(); if (!u?.id) return null;
  seen.set(token, { id: u.id, until: Date.now() + 5 * 60 * 1000 }); if (seen.size > 2000) seen.clear();
  return u.id;
}
function allowed(id) {
  const now = Date.now(), list = (calls.get(id) || []).filter(t => now - t < LIMIT.windowMs);
  if (list.length >= LIMIT.calls) { calls.set(id, list); return false; }
  list.push(now); calls.set(id, list); return true;
}

const off = msg => Object.assign(new Error(msg), { code: 503, off: true });
/* time limits: Vercel stops the function at 60 s, so a service that hangs must leave time for the next one.
   Keys of one service share its servers: when the service is overloaded or hangs, its other keys are skipped and the next
   service is tried at once. They are still tried when a key is refused. Every try gets at least MIN_MS, or isn't started. */
const TOTAL_MS = 54000, MIN_MS = 6000, FIRST_MS = { chat: 12000, main: 18000, read: 30000 };
const familyOf = k => k.replace(/\d+$/, "");
/* try each configured provider in turn; the answer says which one replied */
async function ai({ kind, compact, long, ...args }) {
  const chain = CHAIN(), end = Date.now() + TOTAL_MS, down = new Set(), tried = []; let lastErr = null, allOff = true;
  const call = { gemini, claude, groq, openrouter };
  for (let i = 0; i < chain.length; i++) {
    const k = chain[i], fam = familyOf(k); if (down.has(fam)) continue;
    const left = end - Date.now(); if (left < MIN_MS && tried.length) break;
    const others = new Set(chain.slice(i + 1).map(familyOf).filter(f => f !== fam && !down.has(f))).size;   /* services still to come */
    const ms = others ? Math.max(MIN_MS, Math.min(FIRST_MS[long ? "read" : kind] || FIRST_MS.main, left - others * MIN_MS)) : left, signal = AbortSignal.timeout(ms);
    tried.push(P[k].name);
    try {
      /* the shorter (compact) prompt goes to the two free tiers with small token limits */
      const out = await call[fam]({ ...args, apiKey: P[k].key(), ...(/^(groq|openrouter)/.test(k) && compact ? { messages: compact } : {}), model: modelFor(k, kind, i === 0), signal });
      return { out, by: P[k].name, backup: i > 0 };
    } catch (err) { const e = signal.aborted ? Object.assign(new Error(`${P[k].name} took too long to answer (over ${Math.round(ms / 1000)} s)`), { busy: true }) : err;
      console.error(`${P[k].name} failed:`, e.message); lastErr = e; allOff = allOff && !!e.off; if (e.busy) down.add(fam); }
  }
  if (tried.length > 1 && lastErr) throw allOff ? Object.assign(new Error(`${lastErr.message} (tried: ${tried.join(", ")})`), { code: 503, off: true })
    : Object.assign(new Error("The free AI services are busy right now. Try again in a minute."), { code: 502 });
  throw lastErr || off("No AI API key is set on the server.");
}

/* Groq (OpenAI-compatible): JSON schema output, falling back to JSON object mode, then to a second model */
async function groq({ model, system, messages, tool, maxTokens, signal, apiKey }) {
  const sys = tool ? `${system}\n\nReply ONLY with a JSON object for "${tool.name}" (${tool.description}) matching this JSON schema:\n${JSON.stringify(tool.input_schema)}` : system;
  const formats = tool ? [{ type: "json_schema", json_schema: { name: tool.name, strict: false, schema: tool.input_schema } }, { type: "json_object" }] : [null];
  const models = [model, ...(model !== GROQ_FALLBACK && !process.env.GROQ_MODEL ? [GROQ_FALLBACK] : [])];
  let last = "";
  models: for (const mdl of models) for (const fmt of formats) for (let attempt = 0; attempt < 2; attempt++) {
    const r = await timed(`groq ${mdl} ${fmt?.type || "text"}`, fetch("https://api.groq.com/openai/v1/chat/completions", { method: "POST", signal,
      headers: { authorization: `Bearer ${apiKey || P.groq.key()}`, "content-type": "application/json" },
      body: JSON.stringify({ model: mdl, messages: [{ role: "system", content: sys }, ...messages], temperature: 0.2, max_completion_tokens: Math.max(maxTokens * 2, 6000), ...(fmt ? { response_format: fmt } : {}) }) }));
    if (r.ok) {
      const j = await r.json(), text = String(j.choices?.[0]?.message?.content || "").trim();
      if (!text) { last = "empty answer"; break; }
      if (!tool) return text;
      try { return JSON.parse(text.replace(/^```(json)?\s*|\s*```$/g, "")); } catch (e) { last = "the AI's JSON couldn't be read"; break; }
    }
    const txt = (await r.text()).slice(0, 400); last = `${r.status} ${txt}`;
    if (r.status === 401 || r.status === 403) throw off("The Groq API key on the server is invalid. Replace GROQ_API_KEY in Vercel.");
    if (r.status === 413 || /too large|reduce your message size/i.test(txt)) throw new Error("Groq's free tier can't take a request this large.");
    if (r.status === 429 && /per day|\bTPD\b|\bRPD\b|daily/i.test(txt)) throw off("The free Groq quota for today is used up.");
    if (r.status === 404 || /model.*(not found|does not exist|decommissioned)/i.test(txt)) continue models;
    if (r.status === 400) break;                                          /* format not accepted: next format */
    if (![429, 500, 502, 503, 504].includes(r.status)) throw new Error(`Groq API error ${last}`);
    if (attempt < 1) await new Promise(ok => setTimeout(ok, 2500)); else throw Object.assign(new Error(`Groq is busy or down (${r.status})`), { busy: r.status !== 429 });
  }
  throw new Error(`Groq API error ${last}`);
}

/* OpenRouter (OpenAI-compatible): the last backup. Free models differ in JSON support, so the schema is put in the
   system prompt and the reply is parsed; a daily-quota or key error tells the page to stop using the AI for now */
async function openrouter({ model, system, messages, tool, maxTokens, signal, apiKey }) {
  const sys = tool ? `${system}\n\nReply ONLY with a JSON object for "${tool.name}" (${tool.description}) matching this JSON schema:\n${JSON.stringify(tool.input_schema)}` : system;
  let last = "";
  for (let attempt = 0; attempt < 2; attempt++) {
    const r = await timed(`openrouter ${model}`, fetch("https://openrouter.ai/api/v1/chat/completions", { method: "POST", signal,
      headers: { authorization: `Bearer ${apiKey || P.openrouter.key()}`, "content-type": "application/json" },
      body: JSON.stringify({ model, messages: [{ role: "system", content: sys }, ...messages], temperature: 0.2, max_tokens: Math.max(maxTokens * 2, 6000) }) }));
    if (r.ok) {
      const j = await r.json(), text = String(j.choices?.[0]?.message?.content || "").trim();
      if (j.error || !text) { last = `${j.error?.message || "empty answer"}`; break; }
      if (!tool) return text;
      try { return JSON.parse(text.replace(/^```(json)?\s*|\s*```$/g, "")); } catch (e) { last = "the AI's JSON couldn't be read"; break; }
    }
    const txt = (await r.text()).slice(0, 400); last = `${r.status} ${txt}`;
    if (r.status === 401 || r.status === 403) throw off("The OpenRouter API key on the server is invalid. Replace OPENROUTER_API_KEY in Vercel.");
    if (r.status === 402) throw off("OpenRouter credits are used up. Top up OpenRouter or use a free model.");
    if (r.status === 429 && /per.?day|daily|credits?/i.test(txt)) throw off("The free OpenRouter quota for today is used up.");
    if (![429, 500, 502, 503, 504].includes(r.status)) throw new Error(`OpenRouter API error ${last}`);
    if (attempt < 1) await new Promise(ok => setTimeout(ok, 2500)); else throw Object.assign(new Error(`OpenRouter is busy or down (${r.status})`), { busy: r.status !== 429 });
  }
  throw new Error(`OpenRouter API error ${last}`);
}

/* Google Gemini: structured output via a JSON schema. The REST field names changed over time, so it tries the
   current format, then the older one, then plain JSON mode with the schema in the prompt. */
async function gemini({ model, system, messages, tool, maxTokens, signal, apiKey }) {
  const contents = messages.map(m => ({ role: m.role === "assistant" ? "model" : "user", parts: [{ text: m.content }] }));
  const sys = tool ? `${system}\n\nReply ONLY with a JSON object for "${tool.name}" (${tool.description}) matching this JSON schema:\n${JSON.stringify(tool.input_schema)}` : system;
  const formats = tool ? [
    { responseMimeType: "application/json", responseJsonSchema: tool.input_schema },
    { responseMimeType: "application/json" } ] : [{}];
  /* each Gemini model has its own free daily quota, so when one model's quota is used up the next model is tried before giving up */
  const models = process.env.FINVALUE_MODEL ? [model] : [...new Set([model, GEMINI_FALLBACK, GEMINI_LITE])];
  let last = "", think = true, quotaOut = false, missing = [];   /* low thinking keeps answers fast enough for Vercel's time limit; dropped if a model rejects it */
  models: for (const mdl of models) for (let f = 0; f < formats.length; f++) for (let attempt = 0; attempt < 3; attempt++) {
    const r = await timed(`gemini ${mdl} f${f}${think ? " low" : ""}`, fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(mdl)}:generateContent`, { method: "POST", signal,
      headers: { "x-goog-api-key": apiKey || process.env.GEMINI_API_KEY, "content-type": "application/json" },
      body: JSON.stringify({ systemInstruction: { parts: [{ text: sys }] }, contents, generationConfig: { maxOutputTokens: Math.max(maxTokens * 2, 8192), temperature: 0.2,
        ...(think ? { thinkingConfig: { thinkingLevel: "low" } } : {}), ...formats[f] } }) }));
    if (r.ok) {
      const j = await r.json(), text = (j.candidates?.[0]?.content?.parts || []).map(p => p.text || "").join("").trim();
      if (!text) { last = `empty answer (${j.candidates?.[0]?.finishReason || j.promptFeedback?.blockReason || "no reason"})`; break; }
      if (!tool) return text;
      try { return JSON.parse(text.replace(/^```(json)?\s*|\s*```$/g, "")); } catch (e) { last = "the AI's JSON couldn't be read"; break; }
    }
    const txt = (await r.text()).slice(0, 500); last = `${r.status} ${txt}`;
    if (/API[_ ]?key not valid|API_KEY_INVALID|PERMISSION_DENIED|has been suspended/i.test(txt)) throw off("The Gemini API key on the server is invalid or disabled. Replace GEMINI_API_KEY in Vercel.");
    if (r.status === 429 && /per ?day|PerDay|daily|quota.*exhausted|billing/i.test(txt)) { quotaOut = true; continue models; }   /* this model's daily quota: try the next model */
    if (r.status === 404) { missing.push(mdl); continue models; }                                /* model not available: next model */
    if (r.status === 400 && think && /thinking/i.test(txt)) { think = false; attempt--; continue; }   /* thinking level not supported: same request without it */
    if (r.status === 400) break;                                          /* format not accepted: next format */
    if (![429, 500, 502, 503, 504].includes(r.status)) throw new Error(`Gemini API error ${last}`);
    if (attempt < 1) await new Promise(ok => setTimeout(ok, 2000));
    else throw Object.assign(new Error(`Gemini is busy or down (${r.status})`), { busy: r.status !== 429 });           /* overloaded: hand over to the backup now */
  }
  const notFound = missing.length ? ` (${missing.join(", ")} not available to this key)` : "";
  const outOf = models.filter(m => !missing.includes(m));
  if (quotaOut) throw off(`The free Gemini quota for today is used up${outOf.length > 1 ? ` on ${outOf.join(", ")}` : ""}${notFound}. FinValue uses its rule-based results until it resets (midnight Pacific time), or add GROQ_API_KEY (free) in Vercel as a backup.`);
  throw new Error(`Gemini API error ${last}${missing.length ? ` (${missing.join(", ")} not available to this key)` : ""}`);
}

async function claude({ model, system, messages, tool, maxTokens, signal }) {
  const body = { model, max_tokens: maxTokens, system, messages };
  if (tool) { body.tools = [tool]; body.tool_choice = { type: "tool", name: tool.name }; }
  let last = "";
  for (let attempt = 0; attempt < 3; attempt++) {
    const r = await timed(`claude ${model}`, fetch("https://api.anthropic.com/v1/messages", { method: "POST", signal,
      headers: { "x-api-key": process.env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json" }, body: JSON.stringify(body) }));
    if (r.ok) {
      const j = await r.json();
      if (tool) { const t = (j.content || []).find(c => c.type === "tool_use"); if (!t) throw new Error("The AI gave no structured answer"); return t.input; }
      return (j.content || []).filter(c => c.type === "text").map(c => c.text).join("\n").trim();
    }
    const txt = (await r.text()).slice(0, 400); last = `${r.status} ${txt}`;
    /* out of credits / billing or key problems: tell the page to stop using the AI and fall back to the rules */
    if (/credit balance|billing|purchase credits|spend limit|usage limit/i.test(txt) || r.status === 402)
      throw off("AI credits are used up. Top up the Claude API account (or raise its spend limit); FinValue uses its rule-based results until then.");
    if (r.status === 401 || r.status === 403)
      throw off("The Claude API key on the server is invalid or disabled. Replace ANTHROPIC_API_KEY in Vercel.");
    if (![429, 500, 502, 503, 504, 529].includes(r.status)) break;
    if (attempt < 2) await new Promise(ok => setTimeout(ok, 1500 * (attempt + 1)));
  }
  throw new Error(`Claude API error ${last}`);
}

const clip = (s, n) => String(s ?? "").slice(0, n);

async function run(task, b) {
  if (task === "read") {
    const list = (Array.isArray(b.pages) ? b.pages : []).slice(0, 16);
    const join = per => list.map(p => `=== PAGE ${parseInt(p.n, 10)} ===\n${clip(p.text, per)}`).join("\n\n");
    if (!list.length) throw Object.assign(new Error("No pages to read"), { code: 400 });
    const hints = b.hints ? `\n\nRule-based reader's figures (hints, may be wrong or missing):\n${clip(JSON.stringify(b.hints), 1500)}` : "";
    const msg = pages => [{ role: "user", content: `Annual report: ${clip(b.file, 200)}${hints}\n\nPages:\n\n${pages}` }];
    return ai({ kind: "main", long: true, system: SYSTEM.read, tool: TOOLS.read, maxTokens: 4000, messages: msg(join(12000)),
      compact: msg(join(Math.floor(GROQ_MAX_CHARS / list.length)).slice(0, GROQ_MAX_CHARS)) });
  }
  if (task === "reasons" || task === "fairness" || task === "weights" || task === "review" || task === "board") {
    return ai({ kind: "main", system: SYSTEM[task], tool: TOOLS[task], maxTokens: task === "fairness" ? 2000 : task === "weights" ? 3500 : 2500,
      messages: [{ role: "user", content: `Case data (JSON):\n${clip(JSON.stringify(b.context), 30000)}` }],
      compact: [{ role: "user", content: `Case data (JSON):\n${clip(JSON.stringify(b.context), GROQ_MAX_CHARS)}` }] });
  }
  if (task === "sector") {
    const name = clip(b.company?.name, 200).trim(); if (!name) throw Object.assign(new Error("Give the company name"), { code: 400 });
    return ai({ kind: "chat", system: SYSTEM.sector, tool: TOOLS.sector, maxTokens: 200, messages: [{ role: "user", content: `Company: ${name}\nCIN: ${clip(b.company?.cin, 25) || "not known"}` }] });
  }
  if (task === "listing") {
    const co = b.company || {}, cands = (Array.isArray(b.candidates) ? b.candidates : []).slice(0, 15)
      .filter(x => /^IN[A-Z0-9]{10}$/.test(String(x.isin || ""))).map(x => ({ isin: x.isin, symbol: clip(x.symbol, 20), name: clip(x.name, 60), exchange: clip(x.exchange, 5) }));
    if (!clip(co.name, 200).trim() || !cands.length) throw Object.assign(new Error("Give the company name and candidate listings"), { code: 400 });
    const content = `Company: ${clip(co.name, 200)}\nCIN: ${clip(co.cin, 25) || "not known"}\nISIN printed in the report: ${clip(co.isinInReport, 12) || "none"}\n\nCandidates:\n${cands.map(x => `${x.isin} | ${x.symbol} | ${x.name} | ${x.exchange}`).join("\n")}`;
    const r = await ai({ kind: "chat", system: SYSTEM.listing, tool: TOOLS.listing, maxTokens: 300, messages: [{ role: "user", content }] });
    if (r.out && r.out.isin && !cands.some(x => x.isin === r.out.isin)) r.out = { isin: "", confidence: "Low", reason: "the AI named an ISIN that wasn't in the list" };   /* never a made-up ISIN */
    return r;
  }
  if (task === "chat") {
    const msgs = (Array.isArray(b.messages) ? b.messages : []).slice(-16)
      .filter(m => (m.role === "user" || m.role === "assistant") && m.content).map(m => ({ role: m.role, content: clip(m.content, 4000) }));
    while (msgs.length && msgs[0].role !== "user") msgs.shift();
    if (!msgs.length || msgs[msgs.length - 1].role !== "user") throw Object.assign(new Error("Ask a question first"), { code: 400 });
    const r = await ai({ kind: "chat", maxTokens: 1000, messages: msgs, compact: msgs.slice(-6),
      system: `${SYSTEM.chat}\n\nCurrent case data (JSON):\n${clip(JSON.stringify(b.context), 20000)}` });
    return { out: { reply: r.out }, by: r.by, backup: r.backup };
  }
  throw Object.assign(new Error("Unknown task"), { code: 400 });
}

module.exports = (req, res) => TR.run([], () => handle(req, res));
async function handle(req, res) {
  const originOk = cors(req, res);
  if (req.method === "OPTIONS") { res.statusCode = originOk ? 204 : 403; return res.end(); }
  if (req.method === "GET") { const c = CHAIN();
    return send(res, 200, { ok: true, configured: c.length > 0, provider: c.length ? P[c[0]].name : null, backups: c.slice(1).map(k => P[k].name), model: c.length ? modelFor(c[0], "main", true) : null }); }
  if (req.method !== "POST") return send(res, 405, { error: "Use POST" });
  if (!originOk) return send(res, 403, { error: "This site is not allowed to call the FinValue agent. Add it to ALLOWED_ORIGINS." });
  if (!CHAIN().length) return send(res, 503, { error: "The AI agent isn't set up: add GEMINI_API_KEY (free), GROQ_API_KEY (free) or ANTHROPIC_API_KEY in Vercel's environment variables.", offline: true });
  const TRACE = TR.getStore(), t0 = Date.now();
  try {
    const id = await userOf(String(req.headers.authorization || "").replace(/^Bearer\s+/i, ""));
    if (!id) return send(res, 401, { error: "Sign in to use the AI agent." });
    if (!allowed(id)) return send(res, 429, { error: "Too many AI requests. Wait a few minutes and try again." });
    let b = req.body;
    if (typeof b === "string") { if (b.length > MAX_BODY) return send(res, 413, { error: "Too much text sent to the AI agent." }); b = JSON.parse(b || "{}"); }
    else if (JSON.stringify(b || {}).length > MAX_BODY) return send(res, 413, { error: "Too much text sent to the AI agent." });
    const r = await run(String(b?.task || ""), b || {});
    console.log(`task ${b?.task} by ${r.by} in ${Date.now() - t0}ms: ${TRACE.join("; ")}`);
    return send(res, 200, { ...r.out, _by: r.by, _backup: r.backup, _t: TRACE });
  } catch (e) {
    console.error("agent error", e.message, `after ${Date.now() - t0}ms: ${(TRACE || []).join("; ")}`);
    return send(res, e.code || 502, { error: e.code ? e.message : `The AI agent couldn't answer: ${String(e.message || e).slice(0, 200)}`, offline: !!e.off });
  }
}
module.exports.config = { maxDuration: 60 };
module.exports._test = { run, TOOLS, SYSTEM };
