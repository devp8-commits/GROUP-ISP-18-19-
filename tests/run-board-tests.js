// Checks that a number the case doesn't contain is caught in the AI's Board summary.
// Run: node tests/run-board-tests.js   (no dependencies)
const fs = require("fs"), path = require("path"), html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8"), i = html.indexOf("function strayNumbers");
eval(html.slice(i, html.indexOf("async function aiBoard", i)) + ";global.stray = strayNumbers;");
const facts = { ratio: "1000 : 1463", value: 1234.567, change: -6.4 }; let bad = 0; const ok = (t, c) => { console.log(`${c ? "pass" : "FAIL"}  ${t}`); if (!c) bad++; };
ok("numbers from the case pass, rounded or with commas", !stray("1,000 shares for every 1,463; ₹1,234.57 a share; it falls 6.4%", facts).length);
ok("an invented number is caught", stray("the ratio rises 87.3%", facts)[0] === 87.3);
ok("ordinary small numbers pass", !stray("two companies, 10% higher, 100% of shares", facts).length);
console.log(bad ? `\n${bad} failed` : "\nall board tests pass"); process.exit(bad ? 1 : 0);
