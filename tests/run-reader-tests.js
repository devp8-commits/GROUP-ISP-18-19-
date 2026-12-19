// Regression tests for FinValue's annual-report reader.
// Each fixture is real statement text from a report whose layout once tripped the reader up, with the correct figures.
// Run: node tests/run-reader-tests.js   (no dependencies; reads the reader straight out of index.html)
// To teach the reader a new format: add the report's statement lines and the right answers to reader-fixtures.json,
// change the reader in index.html until every fixture passes, then commit both.
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const a = html.indexOf("const AR_RX = {"), b = html.indexOf("function arValues");
eval(html.slice(a, b) + ";global.parseAnnualReport = parseAnnualReport;");
const fixtures = JSON.parse(fs.readFileSync(path.join(__dirname, "reader-fixtures.json"), "utf8"));
let failed = 0;
for (const fx of fixtures) {
  const pages = fx.pages.map(p => ({ n: p.n, k: p.k, lines: p.lines, sa: true, cons: false }));
  const r = parseAnnualReport({ pages, meta: { cin: "", name: "", face: fx.face || null, kw: {} } });
  const bad = Object.entries(fx.expect).filter(([k, v]) => !(r[k] != null && Math.abs(r[k] - v) <= Math.max(0.01, Math.abs(v) * 1e-6)))
    .map(([k, v]) => `${k}: expected ${v}, got ${r[k]}`);
  Object.entries(fx.checks || {}).forEach(([k, v]) => { if (!String(r.chk?.[k] || "").startsWith(v)) bad.push(`check ${k}: expected "${v}…", got "${r.chk?.[k]}"`); });
  console.log(`${bad.length ? "FAIL" : "pass"}  ${fx.name}`); bad.forEach(x => console.log("      " + x));
  failed += bad.length ? 1 : 0;
}
console.log(`\n${fixtures.length - failed}/${fixtures.length} fixtures pass`);
process.exit(failed ? 1 : 0);
