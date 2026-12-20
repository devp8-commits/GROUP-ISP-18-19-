// Regression tests for FinValue's annual-report reader.
// Each fixture is real statement text from a report whose layout once tripped the reader up, with the correct figures.
// Run: node tests/run-reader-tests.js   (no dependencies; reads the reader straight out of index.html)
// To teach the reader a new format: add the report's statement lines and the right answers to reader-fixtures.json,
// change the reader in index.html until every fixture passes, then commit both.
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const a = html.indexOf("const AR_RX = {"), b = html.indexOf("function arValues");
eval(html.slice(a, b) + ";global.parseAnnualReport = parseAnnualReport;");
// Step 2 (page classification) and Step 3 (row splitting) are tested too, when a fixture page gives "expectK"
const c0 = html.indexOf("/* ── EXTRACTION WORKFLOW"), c1 = html.indexOf("/* find the statement pages"), s0 = html.indexOf("function arSplitRow"), s1 = html.indexOf("/* ── EXTRACTION WORKFLOW");
eval(html.slice(s0, s1) + html.slice(c0, c1) + ";global.classifyPage = classifyPage; global.arSplitRow = arSplitRow;");
const fixtures = JSON.parse(fs.readFileSync(path.join(__dirname, "reader-fixtures.json"), "utf8"));
let failed = 0;
for (const fx of fixtures) {
  const bad0 = [];
  const pages = fx.pages.map(p => { if (!p.expectK && p.expectK !== null) return { n: p.n, k: p.k, lines: p.lines, sa: true, cons: false };
      const lines = p.lines.flatMap(arSplitRow).map(l => l.trim()).filter(Boolean), c = classifyPage(lines);
      if ((c?.k ?? null) !== p.expectK) bad0.push(`p.${p.n} classified as ${c?.k ?? "not a statement"}, expected ${p.expectK ?? "not a statement"}`);
      return c ? { n: p.n, k: c.k, lines, sa: c.sa, cons: c.cons } : null; }).filter(Boolean);
  const r = parseAnnualReport({ pages, meta: { cin: "", name: "", face: fx.face || null, kw: {} } });
  const bad = Object.entries(fx.expect).filter(([k, v]) => !(r[k] != null && Math.abs(r[k] - v) <= Math.max(0.01, Math.abs(v) * 1e-6)))
    .map(([k, v]) => `${k}: expected ${v}, got ${r[k]}`).concat(bad0);
  Object.entries(fx.checks || {}).forEach(([k, v]) => { if (!String(r.chk?.[k] || "").startsWith(v)) bad.push(`check ${k}: expected "${v}…", got "${r.chk?.[k]}"`); });
  console.log(`${bad.length ? "FAIL" : "pass"}  ${fx.name}`); bad.forEach(x => console.log("      " + x));
  failed += bad.length ? 1 : 0;
}
console.log(`\n${fixtures.length - failed}/${fixtures.length} fixtures pass`);
process.exit(failed ? 1 : 0);
