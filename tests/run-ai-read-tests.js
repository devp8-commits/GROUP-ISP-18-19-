// Checks how the AI's reading of a report is merged with the rules' reading.
// Run: node tests/run-ai-read-tests.js   (no dependencies; the AI's answer is simulated)
const fs = require("fs"), path = require("path"), html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
let answer; global.aiReady = async () => true; global.aiCall = async () => answer; global.AI = { name: "Test AI" }; global.SECTOR_PEERS = {};
eval(html.slice(html.indexOf("const AR_KEYS ="), html.indexOf("/* Listed companies: the annual results")) + ";global.aiRead = aiRead;");
const lines = ["Equity share capital 12 71.2 71.2", "Current borrowings 1.8 2.0", "Profit for the year 1,100.1 700.4", "Finance costs 7.3 5.1"];
const F = (cur, line, prev = null) => ({ cur, prev, page: 99, line });
const go = async (over, rule = {}) => { answer = { basis: "standalone", unit: "crore", face_value: 2, borrowings: [], issues: [], figures: { cap: F(71.2, lines[0], 71.2), pat: F(1100.1, lines[2], 700.4), fin: F(7.3, lines[3], 5.1) }, ...over };
  const r = { basis: "Standalone", unit: "₹ crore", face: 2, cap: 1.8, pat: 1100.1, fin: 7.3, eps: 30.89, shares: 0.9, pg: {}, chk: {}, excNone: true, ...rule }; await aiRead(r, { pages: [{ n: 99, lines }] }, "x.pdf"); return r; };
let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
(async () => {
  let r = await go({}); ok("share capital misread by the rules: the AI's traced figure is used and flagged", r.cap === 71.2 && Math.abs(r.shares - 35.6) < 1e-9 && r.ai.cap.bad && /1\.8/.test(r.ai.cap.t));
  ok("a figure both read alike is marked as agreed", r.ai.pat.t === "✓ AI agrees");
  r = await go({ figures: { cap: F(88.8, lines[0]) } }); ok("an AI figure that isn't on the printed line is ignored", r.cap === 1.8);
  r = await go({ figures: { pat: F(7.3, lines[3]) } }, { chk: { pat: "✓ = PBT − tax" } }); ok("a rules figure that passed an accounting check is kept", r.pat === 1100.1 && r.ai.pat.bad);
  r = await go({ unit: "lakh" }); ok("AI in another unit: the rules' figures are kept", r.cap === 1.8 && r.ai.cap.bad);
  r = await go({ basis: "consolidated" }); ok("AI on another basis: the rules' figures are kept", r.cap === 1.8);
  r = await go({}, { fin: null }); ok("a figure the rules missed is filled", r.fin === 7.3);
  console.log(bad ? `\n${bad} failed` : "\nall AI reading tests pass"); process.exit(bad ? 1 : 0);
})();
