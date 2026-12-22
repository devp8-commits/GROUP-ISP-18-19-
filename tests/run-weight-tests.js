// Regression tests for FinValue's suggested weights (annual-report cases).
// Run: node tests/run-weight-tests.js   (no dependencies; reads the weight rules straight out of index.html)
// Checks that the weights follow each case's facts (CALCULATION_RULES.md §2) instead of one fixed set.
const fs=require("fs"); const html=fs.readFileSync(require("path").join(__dirname,"..","index.html"),"utf8");
const cut=(a,b)=>{const i=html.indexOf(a), j=html.indexOf(b,i); if(i<0||j<0) throw a; return html.slice(i,j);};
const fmtLine = html.match(/const fmt = [^\n]*\n/)[0];
eval(fmtLine.replace("const fmt","global.fmt") );
global.sum = w => w.reduce((a,b)=>a+b,0);
const src = cut("const ORDER","/* FinValue case library") + cut("const FEAT_W","/* Annual-report cases") + "const LIBRARY=[];" + cut("function arFacts","/* what's still missing") + cut("/* How reliable each method","function reason(m, co){") + cut("function arValues","/* share price history") + cut("function parsePeersCSV","/* words that mark");
eval(src + ";Object.assign(global,{factSuggest,factReason,methodFactors,parsePeersCSV,ORDER,METH,arValues,suggestFor,sugCache,roundWeights,checkAiWeights,withAiWeights,aiWeightKey});");
global.esc = s => s;
function mk(id, A, B){ // A,B: {pat,patPrev,pbt,fin,dep,oi,equity,debt,cash,shares,vwap,turn,n240,peers,fin_,holding}
  const figs={}; ["pat","patPrev","pbt","fin","dep","oi","equity","debt","cash","shares"].forEach(k=>figs[k]=[A[k],B[k],"",""]);
  const pxo=X=>({used:X.vwap,v90:X.vwap,v10:X.vwap,n:90,n240:X.n240??240,vol240:X.turn*X.shares*1e7,from:"a",to:"b",file:"f"});
  const peo=X=>({mult:X.mult,n:X.peers,peers:[],dropped:[],lo:X.lo??X.mult*0.8,hi:X.hi??X.mult*1.3});
  const c={id, a:{name:A.name,cin:"L1",fin:A.fin_,holding:A.holding}, b:{name:B.name,cin:"L2",fin:B.fin_,holding:B.holding}, rows:{},
    arx:{figs, assume:{cap:12,multA:A.mult,multB:B.mult}, px:{A:pxo(A),B:pxo(B)}, pe:{A:peo(A),B:peo(B)}}};
  const va=arValues(Object.fromEntries(Object.entries(figs).map(([k,v])=>[k,v[0]])),{cap:12,mult:A.mult,vwap:A.vwap,dcf:{}}).res;
  const vb=arValues(Object.fromEntries(Object.entries(figs).map(([k,v])=>[k,v[1]])),{cap:12,mult:B.mult,vwap:B.vwap,dcf:{}}).res;
  ORDER.forEach(m=>c.rows[m]=[va[m]??null,vb[m]??null]); return c;}
const cases = [
 mk("eicher",{name:"Eicher",pat:5041,patPrev:4279,pbt:6400,fin:20,dep:600,oi:1200,equity:21808,debt:300,cash:1500,shares:27.43,vwap:8309.93,turn:0.35,mult:6.97,peers:3},
             {name:"Force",pat:1211,patPrev:800,pbt:1500,fin:60,dep:300,oi:150,equity:4264,debt:100,cash:800,shares:1.318,vwap:24686.6,turn:0.9,mult:4.01,peers:4}),
 mk("ril",{name:"Adani Ent",pat:7000,patPrev:3300,pbt:9000,fin:4000,dep:3000,oi:800,equity:50000,debt:60000,cash:5000,shares:115,vwap:2778,turn:0.25,mult:6.97,peers:3},
          {name:"Reliance",pat:69000,patPrev:67000,pbt:95000,fin:24000,dep:53000,oi:15000,equity:800000,debt:350000,cash:200000,shares:1353,vwap:1290,turn:0.6,mult:4.01,peers:4}),
 mk("thin",{name:"BigCo",pat:1000,patPrev:950,pbt:1300,fin:50,dep:200,oi:50,equity:9000,debt:500,cash:300,shares:10,vwap:1500,turn:0.4,mult:10,peers:6},
          {name:"SmallBank",pat:100,patPrev:90,pbt:130,fin:300,dep:5,oi:5,equity:1500,debt:100,cash:50,shares:5,vwap:300,turn:0.05,mult:8,peers:3,fin_:true}),
];
let failed = 0; const ok = (cond, msg) => { console.log(`${cond ? "pass" : "FAIL"}  ${msg}`); if (!cond) failed++; };
const W = {}; for (const c of cases) { global.D = c; sugCache.clear(); W[c.id] = { a: factSuggest(c, "a").w, b: factSuggest(c, "b").w }; }
for (const [id, w] of Object.entries(W)) {
  ok(sum(w.a) === 100 && sum(w.b) === 100, `${id}: weights total 100% (${w.a.join("/")})`);
  ok(w.a.join() === w.b.join(), `${id}: both companies weighted alike`);
  ok(w.a.every(x => x % 5 === 0), `${id}: weights are multiples of 5%`); }
ok(new Set(Object.values(W).map(w => w.a.join())).size === 3, "different cases get different weights (not one fixed 50/16/18/16/0)");
ok(W.thin.a[0] < W.eicher.a[0], "thinly traded shares lower the market price weight");
ok(W.thin.a[4] > 0 && W.eicher.a[4] === 0, "a bank gets weight on net asset value; a high-return going concern doesn't");
ok(W.ril.a[4] > 0, "return on equity below the capitalisation rate gives book value some weight");
/* rounding: the leftover goes to whoever lost most, not all to the biggest weight */
{ const eq = (a, b) => a.join() === b.join();
  ok(eq(roundWeights([45, 22, 18, 18, 0], [1, 1.1, 0.8, 0.65, 0]), [45, 20, 20, 15, 0]), "45/22/18/18 rounds to 45/20/20/15 (it used to be 50/20/15/15)");
  ok(eq(roundWeights([45, 22, 18, 18, 0], [1, 1.1, 0.5, 0.65, 0]), [45, 20, 15, 20, 0]), "a tie goes to the method more reliable for both companies");
  ok(eq(roundWeights([97, 1, 1, 1, 0], []), [85, 5, 5, 5, 0]), "a method with weight in the model keeps at least 5%");
  ok(eq(roundWeights([0, 0, 0, 0, 40], []), [0, 0, 0, 0, 100]) && eq(roundWeights([0, 0, 0, 0, 0], []), [0, 0, 0, 0, 0]), "one method gets 100%, none gets 0%");
  let bad = 0; for (let i = 0; i < 5000; i++) { const raw = [40, 20, 20, 20, 20].map(b => Math.random() < 0.2 ? 0 : b * (0.3 + Math.random())), t = sum(raw), r = roundWeights(raw, []); if (t && (sum(r) !== 100 || r.some((v, j) => v % 5 || (raw[j] > 0) !== (v > 0) || (raw.every(x => !x || x / t >= 0.05) && Math.abs(v - raw[j] / t * 100) >= 5)))) bad++; }
  ok(!bad, "5,000 random cases: totals 100%, multiples of 5%, never 5 points or more from the exact weight"); }
/* AI suggestions: used only inside the limits, and only for the figures they were made for */
{ const c = cases[0], rule = factSuggest(c, "a").w, O = w => Object.fromEntries(ORDER.map((m, j) => [m, w[j]]));
  const hi = rule.indexOf(Math.max(...rule)), lo = rule.findIndex((v, j) => j !== hi && v > 0), mv = n => rule.map((v, j) => j === hi ? v - n : j === lo ? v + n : v);
  ok(!checkAiWeights(c, rule, O(mv(5))).error, "AI weights 5 points from the rules are accepted");
  ok(!!checkAiWeights(c, rule, O(mv(25))).error, "AI weights more than 20 points from the rules are refused");
  ok(!!checkAiWeights(c, rule, O(rule.map((v, j) => j === hi ? v + 5 : v))).error, "AI weights that don't total 100 are refused");
  ok(!!checkAiWeights(c, rule, O(rule.map((v, j) => j === hi ? v - 3 : j === lo ? v + 3 : v))).error, "AI weights that aren't multiples of 5 are refused");
  const c2 = { ...c, rows: { ...c.rows, CCM: [null, 5] } }, r2 = factSuggest(c2, "a").w, h2 = r2.indexOf(Math.max(...r2));
  ok(!!checkAiWeights(c2, r2, O(r2.map((v, j) => ORDER[j] === "CCM" ? 5 : j === h2 ? v - 5 : v))).error, "AI can't weight a method one company has no value for");
  c.ai = { weights: { key: aiWeightKey(c, rule), w: O(mv(5)), a: {}, b: {} } };
  ok(withAiWeights(c, factSuggest(c, "a")).w.join() === mv(5).join(), "an accepted AI suggestion replaces the rule-based one");
  c.ai.weights.off = true; ok(withAiWeights(c, factSuggest(c, "a")).w.join() === rule.join(), "the valuer can switch back to the rules");
  c.ai.weights = { ...c.ai.weights, off: false, key: "old figures" }; ok(!withAiWeights(c, factSuggest(c, "a")).byAi, "a suggestion for old figures is dropped"); }
console.log(failed ? `\n${failed} failed` : "\nall weight tests pass"); process.exit(failed ? 1 : 0);
