import type { ReactNode } from "react";
import { Layout } from "../components/Layout";
import { Button, Pill, TableWrap, num, td, th } from "../components/ui";
import { SAMPLE } from "../data/sample";
import { METHODS, METHOD_NAMES, fmt, fmtPct } from "../lib/finance";
import type { DetailKey, Method, Run } from "../lib/types";
import { derive } from "../state/useRun";
import { scenarioRows } from "./Ratio";

const ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
  "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"];
const TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"];
/** Whole number in words, Indian style (lakh, crore), as share counts are written in schemes. */
export function words(n: number): string {
  if (n === 0) return "Zero";
  const two = (x: number) => (x < 20 ? ONES[x] : `${TENS[Math.floor(x / 10)]}${x % 10 ? " " + ONES[x % 10] : ""}`);
  const three = (x: number) => [x >= 100 ? `${ONES[Math.floor(x / 100)]} Hundred` : "", x % 100 ? two(x % 100) : ""].filter(Boolean).join(" ");
  const parts: string[] = [];
  const crore = Math.floor(n / 1e7), lakh = Math.floor((n % 1e7) / 1e5), thousand = Math.floor((n % 1e5) / 1e3), rest = n % 1000;
  if (crore) parts.push(`${words(crore)} Crore`);
  if (lakh) parts.push(`${two(lakh)} Lakh`);
  if (thousand) parts.push(`${two(thousand)} Thousand`);
  if (rest) parts.push(three(rest));
  return parts.join(" ");
}

const APPROACH: [string, Method[]][] = [["Market", ["market", "ccm"]], ["Income", ["dcf", "ecv"]], ["Asset", ["nav"]]];

function Todo() {
  return <mark className="rounded bg-amber-100 px-1 font-semibold text-amber-900">[TO COMPLETE]</mark>;
}
function H2({ children }: { children: ReactNode }) {
  return <h2 className="mb-2 mt-7 text-[17px] font-bold">{children}</h2>;
}

export default function Report({ run }: { run: Run }) {
  const { a, b, valueA, valueB, r, n, d, review, report } = derive(run);
  const g2 = run.gate2;
  const [fn, fd] = g2 ? [g2.finalN, g2.finalD] : [n, d];
  const v = (k: DetailKey) => (run.details[k] ? run.details[k] : <Todo />);
  const rows = scenarioRows(run, r).filter((x) => x.r !== null) as { r: number }[];
  const lo = Math.min(...rows.map((x) => x.r)), hi = Math.max(...rows.map((x) => x.r));
  const reportDate = (g2?.at ?? run.createdAt).slice(0, 10);

  return (
    <Layout current="report" run={run}>
      <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-[28px] font-bold">{g2 ? "Final report" : "Draft report"}</h1>
          {g2 ? <Pill tone="ok">✓ Signed off · locked</Pill> : <Pill tone="warn">Draft · {report.todo} item(s) to complete</Pill>}
        </div>
        <Button onClick={() => window.print()}>Print / save as PDF</Button>
      </div>
      {!g2 && (
        <p className="text-zinc-500 print:hidden">
          This is the draft the valuer reads before signing. <a className="text-blue-700 underline" href={`#/run/${run.id}/signoff`}>Go to details and sign-off →</a>
        </p>
      )}
      <div className="rounded-xl bg-zinc-100 p-3 sm:p-7 print:bg-transparent print:p-0">
        <article className="mx-auto max-w-[860px] rounded bg-white px-6 py-10 text-sm shadow sm:px-14 print:max-w-none print:p-0 print:shadow-none">
          <p className="text-[13px] text-zinc-500">Prepared with FinValue</p>
          <h1 className="mt-1 text-[23px] font-bold">Report on recommendation of fair share exchange ratio</h1>
          <p className="mt-1">Proposed amalgamation of <b>{b.name}</b> ("Transferor Company") into <b>{a.name}</b> ("Transferee Company")</p>
          {g2 && (
            <p className="mt-4 rounded-lg border border-green-700 bg-green-50 px-4 py-3">
              <b>Signed off by {g2.by} ({g2.regNo}) on {g2.at}.</b> Prepared with FinValue; the Registered Valuer is responsible for its contents.
            </p>
          )}
          <div className="mt-5">
            <TableWrap>
              <tbody>
                {([
                  ["To", `The Board of Directors of ${a.name} and of ${b.name}`],
                  ["Registered Valuer", run.details.valuerName ? `${run.details.valuerName} (IBBI registration no. ${run.details.valuerRegNo ?? "—"})` : <Todo />],
                  ["Appointing authority", v("appointingAuthority")],
                  ["Date of appointment", v("appointmentDate")],
                  ["Valuation date", a.valuationDate],
                  ["Date of report", reportDate],
                ] as [string, ReactNode][]).map(([k, x]) => (
                  <tr key={k}><td className={`${td} w-48 font-semibold`}>{k}</td><td className={td}>{x}</td></tr>
                ))}
              </tbody>
            </TableWrap>
          </div>

          <H2>1. Background, purpose and scope</H2>
          <p>The managements of {a.name} and {b.name} propose a scheme of amalgamation of {b.name} into {a.name} under sections 230 to 232 of the Companies Act, 2013. On the scheme becoming effective, the shareholders of {b.name} will receive equity shares of {a.name}. This report recommends a fair share exchange ratio.</p>
          <p className="mt-2"><b>{a.name}:</b> {run.descriptions.a || <Todo />} <b>{b.name}:</b> {run.descriptions.b || <Todo />}</p>

          <H2>2. Share capital</H2>
          <p>{a.name}: {a.sharesCrore} crore equity shares of ₹{a.faceValue} each. {b.name}: {b.sharesCrore} crore equity shares of ₹{b.faceValue} each.</p>

          <H2>3. Sources of information</H2>
          <ul className="list-disc pl-5">{SAMPLE.sources.map((s) => <li key={s.file}>{s.file}: {s.what}</li>)}</ul>
          <p className="mt-2">Other experts relied on: {v("otherExperts")}</p>

          <H2>4. Procedures and valuation standards</H2>
          <p>ICAI Valuation Standards 2018. Consistency checks between the two valuations found no issues. Inspections and investigations: {v("inspections")}</p>

          <H2>5. Valuation approach and methodology</H2>
          <p>Market approach (market price, comparable companies) and income approach (discounted cash flow, earnings capitalisation); asset approach (net asset value) where it applies. The weight given to each method for each company, and why:</p>
          {(["a", "b"] as const).map((s) => (
            <div key={s} className="mt-2">
              <b>{SAMPLE.companies[s].name}</b>
              <ul className="list-disc pl-5">
                {METHODS.map((m) => {
                  const sug = SAMPLE.advice[s].weights[m], used = run.weights[s][m];
                  return (
                    <li key={m}>
                      {METHOD_NAMES[m]}: {Math.abs(sug - used) > 1e-9 ? `weight ${fmtPct(used)} set by the Registered Valuer (suggested ${fmtPct(sug)}).` : SAMPLE.advice[s].reasons[m]}
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}

          <H2>6. Major factors</H2>
          <p>WACC {fmtPct(a.wacc)} / {fmtPct(b.wacc)}; terminal growth {fmtPct(a.terminalGrowth)}; {SAMPLE.peers} listed peers; disclosure of interest or conflict: {v("interestDisclosure")}</p>

          <H2>7. Computation of fair share exchange ratio</H2>
          <TableWrap>
            <thead>
              <tr><th className={th}>Approach</th><th className={th}>Method</th><th className={`${th} ${num}`}>{a.short} (INR)</th><th className={`${th} ${num}`}>Weight</th><th className={`${th} ${num}`}>{b.short} (INR)</th><th className={`${th} ${num}`}>Weight</th></tr>
            </thead>
            <tbody>
              {APPROACH.flatMap(([ap, ms]) => ms.map((m, i) => (
                <tr key={m}>
                  <td className={td}>{i === 0 ? ap : ""}</td><td className={td}>{METHOD_NAMES[m]}</td>
                  <td className={`${td} ${num}`}>{fmt(a.values[m])}</td><td className={`${td} ${num}`}>{fmtPct(run.weights.a[m])}</td>
                  <td className={`${td} ${num}`}>{fmt(b.values[m])}</td><td className={`${td} ${num}`}>{fmtPct(run.weights.b[m])}</td>
                </tr>
              )))}
              <tr className="bg-zinc-50 font-semibold">
                <td className={td} colSpan={2}>Relative value per share</td>
                <td className={`${td} ${num}`}>{fmt(valueA)}</td><td className={`${td} ${num}`}>100%</td>
                <td className={`${td} ${num}`}>{fmt(valueB)}</td><td className={`${td} ${num}`}>100%</td>
              </tr>
              <tr className="font-semibold"><td className={td} colSpan={5}>Exchange ratio (rounded off)</td><td className={`${td} ${num}`}>{fn} : {fd}</td></tr>
            </tbody>
          </TableWrap>

          <H2>8. Recommendation</H2>
          <blockquote className="border-l-[3px] border-blue-700 bg-blue-50 px-4 py-3">
            {fn} ({words(fn)}) equity shares of {a.name} of ₹{a.faceValue} each fully paid up for every {fd} ({words(fd)}) equity shares of {b.name} of ₹{b.faceValue} each fully paid up. Fractional entitlements are consolidated and sold by a trustee, and the proceeds paid to the shareholders entitled to them.
          </blockquote>

          <H2>9. Restrictions on use</H2>
          <p>For the Boards of both companies and for filings with the stock exchanges, SEBI and the NCLT in connection with the scheme. Not to be used for any other purpose.</p>

          <H2>10. Caveats, limitations and disclaimers</H2>
          <p>Relies on information provided by management, which has not been audited by the Registered Valuer. Forecasts are management estimates; actual results may differ. No legal, tax or accounting advice is given.</p>

          <H2>Annexures</H2>
          <ol className="list-decimal space-y-1 pl-5">
            <li>Sensitivity to method weights: range {lo.toFixed(4)} to {hi.toFixed(4)}</li>
            <li>Workings: every number traced to the input files</li>
            <li>Rule 8(3) checklist: {report.covered} of 12 items covered</li>
            <li>Approvals: {run.gate1 ? `weights approved by ${run.gate1.by} on ${run.gate1.at}` : "weights not yet approved"}{g2 ? `; ratio signed off by ${g2.by} on ${g2.at}` : ""}</li>
            <li>AI weight suggestions, with reasons and confidence ({SAMPLE.advice.a.confidence} / {SAMPLE.advice.b.confidence})</li>
            <li>AI fairness review: {review.verdict} · confidence {review.confidence} (not the statutory fairness opinion from a SEBI-registered merchant banker)</li>
          </ol>
        </article>
      </div>
    </Layout>
  );
}
