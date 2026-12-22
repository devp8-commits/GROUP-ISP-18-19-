// Two independent calculations of one whole case must agree: the website's own functions and tests/worked_example.py.
// Run: node tests/run-worked-example-test.js   (needs python3)
const fs = require("fs"), path = require("path"), cp = require("child_process"), html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw new Error("marker not found: " + a); return html.slice(i, j); };
global.sum = w => w.reduce((a, b) => a + b, 0); global.esc = s => s;
eval(html.match(/const fmt = [^\n]*\n/)[0].replace("const fmt", "global.fmt"));
eval(cut("const ORDER", "/* FinValue case library") + cut("const FEAT_W", "/* Annual-report cases") + "const LIBRARY=[];" + cut("function arFacts", "/* what's still missing") + cut("/* How reliable each method", "function reason(m, co){") + cut("function arValues", "/* share price history (NSE") + cut("function csvSplit", "/* words that mark each sector")
  + ";Object.assign(global,{factSuggest,parsePeersCSV,parsePriceCSV,arValues,arFacts,ORDER});");
const inp = JSON.parse(fs.readFileSync(path.join(__dirname, "worked-example.json"), "utf8")), py = JSON.parse(cp.execFileSync("python3", [path.join(__dirname, "worked_example.py"), "--json"], { encoding: "utf8" }));
let bad = 0; const ok = (t, a, b, tol = 0.005) => { const c = Math.abs(a - b) <= tol; console.log(`${c ? "pass" : "FAIL"}  ${t}: website ${a}, independent ${b}`); if (!c) bad++; };
const as = inp.assumptions, dcf = { g: as.growth_pct, gT: as.long_term_growth_pct, tax: as.tax_pct }, sides = ["transferee", "transferor"], c = { id: "w", rows: {}, a: {}, b: {}, arx: { figs: {}, assume: { cap: as.capitalisation_rate_pct, ...dcf }, px: {}, pe: {} } };
sides.forEach((s, i) => { const co = inp.companies[s], C = "AB"[i]; c["ab"[i]] = { name: co.name, cin: "L" };
  c.arx.px[C] = parsePriceCSV("Date,close,VOLUME,VALUE\n" + co.prices.map(r => r.join(",")).join("\n"), inp.valuation_date);
  c.arx.pe[C] = parsePeersCSV("company,market_cap_cr,borrowings_cr,cash_cr,ebitda_cr,minority_interest_cr\n" + co.peers.map(p => [`"${p.company}"`, (p.close * p.shares_cr).toFixed(2), p.borrowings_cr, p.cash_cr, p.ebitda_cr, p.minority_interest_cr].join(",")).join("\n"));
  Object.entries(co.figures).forEach(([k, v]) => { (c.arx.figs[k] ??= [null, null, "", ""])[i] = v; });
  const v = arValues(co.figures, { cap: as.capitalisation_rate_pct, mult: c.arx.pe[C].mult, vwap: c.arx.px[C].used, dcf }).res;
  ORDER.forEach(m => { (c.rows[m] ??= [null, null])[i] = v[m] ?? null; }); });
sides.forEach((s, i) => { const w = py.workings[s]; ORDER.forEach(m => ok(`${inp.companies[s].name} ${m}`, c.rows[m][i], py.values[s][m]));
  ok(`${inp.companies[s].name} peer multiple`, c.arx.pe["AB"[i]].mult, w.multiple); const f = arFacts(c, "ab"[i]); ok(`${inp.companies[s].name} EBITDA quoted in the reasons`, f.ebitda, w.ebitda); ok(`${inp.companies[s].name} maintainable profit quoted in the reasons`, f.fmp, w.maintainable); });
const W = factSuggest(c, "a").w; ORDER.forEach((m, j) => ok(`weight ${m}`, W[j], py.weights[j], 0));
const relV = i => ORDER.reduce((t, m, j) => t + c.rows[m][i] * W[j] / 100, 0); ok("ratio", +(relV(1) / relV(0)).toFixed(4), +py.ratio.toFixed(4), 0.0001); 
global.D = { form: "fixA", basis: 1000, arx: {} }; global.st = { wA: W, wB: W }; global.rel = (w, co) => relV(co === "a" ? 0 : 1); eval(cut("const pairOn =", "const ratioStr") + ";global.ratioPair = ratioPair;");
ratioPair(relV(1) / relV(0)).forEach((v, i) => ok(i ? "stated ratio, transferor shares" : "stated ratio, transferee shares", v, py.stated[i], 0));
console.log(bad ? `\n${bad} differ` : "\nboth calculations agree"); process.exit(bad ? 1 : 0);
