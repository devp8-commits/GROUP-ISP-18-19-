// Checks how the AI agent hands over between services (no real calls: fetch is simulated, time runs 100× faster).
// Run: node tests/run-agent-tests.js
Object.assign(process.env, { GEMINI_API_KEY: "g1", GEMINI_API_KEY_BACKUP: "g2", GROQ_API_KEY: "q1", OPENROUTER_API_KEY: "o1" });
const fs = require("fs"), path = require("path"), Module = require("module");
const src = fs.readFileSync(path.join(__dirname, "..", "api", "agent.js"), "utf8").replace(/TOTAL_MS = 54000, MIN_MS = 6000, FIRST_MS = \{[^}]*\}/, "TOTAL_MS = 540, MIN_MS = 60, FIRST_MS = { chat: 120, main: 180, read: 300 }").replace(/setTimeout\(ok, \d+\)/g, "setTimeout(ok, 5)");
const m = new Module("agent"); m.paths = module.paths; m._compile(src, path.join(__dirname, "agent-test.js")); const { run } = m.exports._test;
console.error = () => {}; let calls, plan;
const svc = u => /googleapis/.test(u) ? "gemini" : /groq/.test(u) ? "groq" : "openrouter";
global.fetch = (u, o) => { const s = svc(u), key = o.headers["x-goog-api-key"] || o.headers.authorization.slice(7); calls.push(s + ":" + key); const p = plan[s];
  if (p === "hang") return new Promise((_, no) => o.signal.addEventListener("abort", () => no(new Error("aborted"))));
  const body = JSON.stringify({ summary: "ok", points: [] });
  return Promise.resolve({ ok: p === 200, status: p, text: async () => p === "badkey" ? "" : p === 400.1 ? "" : "busy", json: async () => s === "gemini" ? { candidates: [{ content: { parts: [{ text: body }] } }] } : { choices: [{ message: { content: body } }] } }); };
const go = async p => { plan = p; calls = []; const t = Date.now(); try { const r = await run("review", { context: {} }); return { by: r.by, ms: Date.now() - t }; } catch (e) { return { err: e.message, code: e.code, ms: Date.now() - t }; } };
let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
(async () => {
  let r = await go({ gemini: 200 }); ok("Gemini answers when it can", r.by === "Gemini" && calls.length === 1);
  r = await go({ gemini: 503, groq: 200 }); ok("Gemini overloaded: its other keys are skipped and Groq answers", r.by === "Groq" && !calls.includes("gemini:g2"));
  r = await go({ gemini: "hang", groq: 200 }); ok("Gemini hangs: Groq still gets its turn, well inside the limit", r.by === "Groq" && r.ms < 300);
  r = await go({ gemini: "hang", groq: "hang", openrouter: 200 }); ok("Gemini and Groq hang: OpenRouter still answers", r.by === "OpenRouter" && r.ms < 540);
  r = await go({ gemini: "hang", groq: "hang", openrouter: "hang" }); ok("all hang: a short, clear message before the time limit", /busy right now/.test(r.err) && r.code === 502 && r.ms < 600);
  console.log(bad ? `\n${bad} failed` : "\nall agent tests pass"); process.exit(bad ? 1 : 0);
})();
