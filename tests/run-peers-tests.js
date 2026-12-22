// Checks that the peer lists agree everywhere: the weekly job, the site and the AI agent.
// Run: node tests/run-peers-tests.js   (no dependencies)
const fs = require("fs"), path = require("path"), root = path.join(__dirname, "..");
const read = f => fs.readFileSync(path.join(root, f), "utf8"), html = read("index.html");
const cut = (a, b) => html.slice(html.indexOf(a), html.indexOf(b, html.indexOf(a)));
const line = a => cut(a, "\n");
eval(line("const normCo =").replace("const normCo", "global.normCo") + "\n" + cut("const SECTOR_RX = [", "/* the sector used for a case's peers").replace(/^const (\w+) =/gm, "global.$1 ="));
const uni = Object.fromEntries(Object.entries(JSON.parse(read("tools/market_data/peers_universe.json"))).filter(([k]) => k[0] !== "_"));
const agent = eval(read("api/agent.js").match(/const SECTORS = (\[[\s\S]*?\]);/)[1]);
let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
const same = (a, b) => JSON.stringify([...a].sort()) === JSON.stringify([...b].sort());
ok("the site and the weekly job list the same peers", same(Object.keys(uni), Object.keys(SECTOR_PEERS)) && Object.keys(uni).every(k => same(uni[k].map(p => p.name), SECTOR_PEERS[k])));
ok("the AI agent knows every sector", same(agent.filter(s => s !== "Other"), Object.keys(uni)));
ok("every sector has words to recognise it by", same(SECTOR_RX.map(r => r[0]), Object.keys(uni)));
ok("every sector has at least 4 companies", Object.values(uni).every(l => l.length >= 4));
const syms = Object.values(uni).flat().map(p => p.nse); ok("no company is in two sectors", new Set(syms).size === syms.length);
for (const [n, s] of [["GE Vernova T&D India Limited", "Electrical & power equipment"], ["Siemens Energy India Limited", "Electrical & power equipment"], ["CG POWER AND INDUSTRIAL SOLUTIONS LIMITED", "Electrical & power equipment"],
  ["Waaree Energies Limited", "Solar & wind equipment"], ["Adani Power Limited", "Power generation"], ["EICHER MOTORS LIMITED", "Two-wheelers"], ["BIRLASOFT LIMITED", "IT services"], ["Some Unknown Company Ltd", null]])
  ok(`${n} → ${s}`, knownSector(n) === s);
console.log(bad ? `\n${bad} failed` : "\nall peers tests pass"); process.exit(bad ? 1 : 0);
