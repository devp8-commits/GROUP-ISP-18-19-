// Checks on what was read from an annual report: one-off items' sign, total equity, part-year periods, newer filings, wrong listings.
// Run: node tests/run-report-checks-tests.js   (no dependencies)
const fs = require("fs"), path = require("path"), html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const grab = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw new Error("marker not found: " + a); return html.slice(i, j); };
let doc = null; global.mdFundamentals = async () => doc;
eval(grab("const AR_RX = {", "function arValues(") + grab("async function listingMisfit", "/* steps 1-3 in order") + ";Object.assign(global,{parseAnnualReport,finalChecks,arPeriod,listingMisfit});");
let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
const read = (bs, pl, meta = {}) => parseAnnualReport({ pages: [{ n: 1, k: "bs", lines: ["Balance sheet (₹ in crore)", ...bs], sa: true, cons: false }, { n: 2, k: "pl", lines: ["Statement of profit and loss (₹ in crore)", ...pl], sa: true, cons: false }], meta: { cin: "", name: "", face: 1, kw: {}, ...meta } });
const BS = ["Equity share capital 101.75 101.18", "Other equity 53,027.85 49,661.69", "Total equity 53,129.60 49,762.87"], PL = ["Total income 50,000.00 48,000.00", "Total expenses 44,389.87 41,839.28", "Exceptional items 1,470.16 1,313.64", "Profit before tax 4,139.97 4,847.08", "Total tax expense 1,066.35 1,225.90", "Profit for the year 3,073.62 3,621.18", "Basic 30.23 35.83"];
(async () => {
  let r = read(BS, PL); ok("Jindal Steel FY26: a loss printed without brackets is read as a loss", Math.abs(r.exc + 1470.16) < 0.01 && Math.abs(r.excPrev + 1313.64) < 0.01 && !r.excSign);
  r = finalChecks(read(BS, PL.slice(2))); ok("sign can't be confirmed: the valuer is asked", r.hold.some(h => /gain or a loss/.test(h)));
  r = finalChecks(read(["Equity share capital 101.75 101.18", "Other equity 53,027.85 49,661.69", "Total equity 80,859.61 75,000.00"], PL)); ok("total equity that doesn't add up: the valuer is asked", r.hold.some(h => /total equity/.test(h)));
  r = read(["Equity share capital 101.75 101.18", "Other equity 53,027.85 49,661.69", "Total equity 80,859.61 75,000.00", "Equity attributable to shareholders 53,129.60 49,762.87"], PL); ok("the equity line that adds up is preferred", r.equity === 53129.6);
  r = finalChecks(read(BS, PL)); ok("a clean report raises nothing", !r.hold.length && !r.warns.length);
  r = finalChecks(Object.assign(read(["Equity share capital 1.80 1.80", "Other equity 4,310.10 3,300.00", "Total equity 4,381.30 3,371.20"], ["Profit before tax 1,487.50 806.20", "Total tax expense 387.40 206.20", "Profit for the year 1,100.10 600.00", "Basic 30.89 16.85"], { face: 2 }), { filedShares: { n: 35.6, y: "2026-03-31" } }));
  ok("Siemens Energy FY25: shares corrected and equity then adds up, so nothing is held", Math.abs(r.shares - 35.61) < 0.01 && !r.hold.length && /^✓/.test(r.chk.equity));
  const P = (l, cin) => arPeriod([{ lines: l }], cin);
  let p = P(["for the year ended 30 September 2025", "Year ended 30 September 2025 Period from 7 February 2024 to 30 September 2024"]); ok("a short first period in the previous column is found", p?.which === "prev" && p.days === 237);
  p = P(["for the year ended 30 September 2025", "Period from 7 February 2024 to", "30 September 2025 30 September 2024"]); ok("the same with the heading split over lines", p?.which === "prev" && p.days === 237);
  ok("found from the CIN when the heading doesn't say", P(["for the year ended 30 September 2025"], "U28110MH2024PLC418770")?.which === "prev");
  ok("two full years: nothing found", P(["for the year ended March 31, 2026", "Year ended March 31, 2026 Year ended March 31, 2025"], "L31102UP1957PLC193993") === null);
  ok("a full year written as 'from ... to ...' is fine", P(["for the period from April 1, 2025 to March 31, 2026"]) === null);
  r = finalChecks(Object.assign(read(BS, PL), { period: { which: "prev", days: 237, from: "2024-02-07", to: "2024-09-30" } })); ok("a part-year profit is left out", r.patPrev === null && r.partPrev && r.warns.length === 1);
  r = finalChecks(Object.assign(read(BS, PL), { newerFiled: "2027-03-31", xbYear: "2026-03-31" })); ok("a newer filed year gives a warning", /newer annual report/.test(r.warns[0]));
  const px = v => "Date,close,VOLUME,VALUE\n" + Array.from({ length: 90 }, (_, i) => `2026-08-${10 + i % 20},700,70,${v}`).join("\n");
  ok("JSL Industries (₹50,000 a day) is rejected for Jindal Steel's report", /trades only/.test(await listingMisfit({ equity: 53129.6, shares: 101.75 }, "X", px(50000))));
  doc = { years: { "2026-03-31": { standalone: { shares: 101.75 } } } }; ok("the right listing is accepted", await listingMisfit({ equity: 53129.6, shares: 101.75 }, "X", px(9e8)) === null);
  doc = { years: { "2026-03-31": { standalone: { shares: 3 } } } }; ok("a listing with another share count is rejected", /share count/.test(await listingMisfit({ equity: 53129.6, shares: 101.75, pat: 3073.62, eps: 30.23 }, "X", px(9e8))));
  console.log(bad ? `\n${bad} failed` : "\nall report check tests pass"); process.exit(bad ? 1 : 0);
})();
