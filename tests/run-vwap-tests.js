/* VWAP_RULES.md step 1: which listed share is the company? Runs the helpers from index.html against a slice of the
   exchange list (tests/listing-fixtures.json, copied from symbols.json on the market-data branch).   node tests/run-vwap-tests.js */
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const grab = (from, to) => { const i = html.indexOf(from), j = html.indexOf(to, i); if (i < 0 || j < 0) throw new Error("marker not found: " + from); return html.slice(i, j); };
const code = [grab("const normCo =", "\n/* \"TATA POWER"), grab("const isinOk =", "/* up to 15 listed equities")].join("\n");
const sy = require("./listing-fixtures.json");
const env = new Function("mdSymbols", code + "\nreturn { isinOk, isEquityIsin, coNameFit, isinByName };")(async () => sy);
const cases = [
  ["CG POWER AND INDUSTRIAL SOLUTIONS LIMITED", "INE067A01029"], ["GE Vernova T&D India Limited", "INE200A01026"],
  ["Reliance Industries Limited", "INE002A01018"], ["Adani Enterprises Limited", "INE423A01024"], ["Eicher Motors Limited", "INE066A01021"],
  ["Force Motors Limited", "INE451A01017"], ["Tata Power Company Limited", "INE245A01021"], ["Larsen & Toubro Limited", "INE018A01030"],
  ["Sun Pharmaceutical Industries Limited", "INE044A01036"], ["Tata Consultancy Services Limited", "INE467B01029"], ["UNO Minda Limited", "INE405E01023"],
  ["Praveg Limited", "INE722B01019"], ["Some Unlisted Private Limited", null], ["Tata Limited", null] ];
let bad = 0;
(async () => {
  for (const [n, want] of cases) { const got = (await env.isinByName(n))?.isin || null, ok = got === want; if (!ok) bad++;
    console.log(`${ok ? "pass" : "FAIL"}  ${n} → ${got || "no match"}${ok ? "" : " (want " + want + ")"}`); }
  for (const [s, want] of [["INE067A01029", true], ["INE067A01028", false], ["INE180C07221", false], ["INE067A0102", false]]) {
    const ok = env.isEquityIsin(s) === want; if (!ok) bad++; console.log(`${ok ? "pass" : "FAIL"}  equity ISIN check ${s} → ${!want ? "rejected" : "accepted"}`); }
  console.log(bad ? `\n${bad} failed` : "\nall VWAP listing tests pass"); process.exit(bad ? 1 : 0);
})();
