// Checks FinValue's test of the shares outstanding (profit ÷ EPS and the NSE filing).
// Run: node tests/run-shares-tests.js   (no dependencies)
const fs = require("fs"), path = require("path"), html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
eval(html.slice(html.indexOf("const SHARE_OK ="), html.indexOf("function arValues(")) + ";global.checkShares = checkShares;");
let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
const mk = (shares, pat, eps, filed) => checkShares({ shares, pat, eps, pg: {}, filedShares: filed ? { n: filed, y: "2026-03-31" } : undefined });
let r = mk(0.9, 1100.1, 30.89, 35.6); ok("Siemens Energy FY25: 0.9 cr misread, corrected to 35.61 cr", Math.abs(r.shares - 35.61) < 0.01 && !r.sharesBad && /^corrected/.test(r.chk.shares));
r = mk(25.605, 608.33, 23.76, 25.605); ok("GE Vernova: agrees, unchanged", r.shares === 25.605 && /^✓/.test(r.chk.shares));
r = mk(0.9, 1100.1, 30.89); ok("no filing to settle it: kept, flagged, case not created by itself", r.shares === 0.9 && r.sharesBad);
r = mk(35.6, 1100.1, 3.089, 35.6); ok("EPS misread but the filing backs the share count: kept", r.shares === 35.6 && !r.sharesBad);
r = mk(15, 100, 10); ok("shares issued during the year: warning only", r.shares === 15 && !r.sharesBad && /^check/.test(r.chk.shares));
r = mk(10, -50, -5); ok("a loss-making company is tested too", /^✓/.test(r.chk.shares));
r = mk(10, 50, null); ok("no EPS and no filing: nothing claimed", r.shares === 10 && !r.chk.shares);
console.log(bad ? `\n${bad} failed` : "\nall shares tests pass"); process.exit(bad ? 1 : 0);
