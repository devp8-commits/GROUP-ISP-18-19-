import { Layout } from "../components/Layout";
import { Actions, Button, Card, PageHead, Panel, Pill, TableWrap, num, severityLabel, severityTone, td, th, verdictTone, type Tone } from "../components/ui";
import { SAMPLE } from "../data/sample";
import { effectiveCompanies } from "../lib/companies";
import { METHODS, fmt, ratioPer1000, swapRatio, weightedValue } from "../lib/finance";
import type { Run, Weights } from "../lib/types";
import { derive } from "../state/useRun";

type Row = { name: string; wa: Weights; wb: Weights; r: number | null; approved?: boolean };

export function scenarioRows(run: Run, approvedR: number): Row[] {
  const { a, b } = effectiveCompanies(run);
  const rows: Row[] = [{ name: "approved", wa: run.weights.a, wb: run.weights.b, r: approvedR, approved: true }];
  for (const [name, w] of Object.entries(SAMPLE.scenarios)) {
    let r: number | null = null;
    try { r = swapRatio(weightedValue(a.values, w), weightedValue(b.values, w)); } catch { r = null; }
    rows.push({ name: name.replace(/_/g, " "), wa: w, wb: w, r });
  }
  return rows;
}

export default function Ratio({ run }: { run: Run }) {
  const { a, b, valueA, valueB, r, n, d, review } = derive(run);
  const rows = scenarioRows(run, r);
  const rs = rows.map((x) => x.r).filter((x): x is number => x !== null);
  const lo = Math.min(...rs), hi = Math.max(...rs);
  const pos = (x: number) => (hi === lo ? 50 : ((x - lo) / (hi - lo)) * 100);
  const ws = (w: Weights) => METHODS.map((m) => Math.round(w[m] * 100)).join(" / ");
  const s = (k: number) => (k === 1 ? "" : "s");
  const majors = review.findings.filter((f) => f.severity === "major" || f.severity === "fail");
  const others = rows.slice(1).filter((x) => x.r !== null) as (Row & { r: number })[];
  const up = others.reduce((x, y) => (y.r > x.r ? y : x), others[0]);
  const dn = others.reduce((x, y) => (y.r < x.r ? y : x), others[0]);

  const notes: { tone?: Tone; body: React.ReactNode }[] = [
    { tone: verdictTone(review.verdict), body: <><b>Verdict: {review.verdict}</b> · confidence {review.confidence}. {majors.length ? `${majors.length} finding(s) need the valuer's attention.` : "No major findings."}</> },
    ...majors.slice(0, 4).map((f) => ({ tone: (f.severity === "fail" ? "bad" : "warn") as Tone, body: <b>{f.title}</b> })),
  ];
  if (up && dn) notes.push({ body: <>Weighting <b>{up.name}</b> raises the ratio to {up.r.toFixed(4)}; <b>{dn.name}</b> lowers it to {dn.r.toFixed(4)}.</> });

  return (
    <Layout current="ratio" run={run} aside={<Panel title="FinValue assistant" notes={notes} />}>
      <PageHead title="Share exchange ratio" lead="At the approved weights, stated the way real schemes state it: one side fixed at 1000 shares. The valuer chooses the final ratio at sign-off." />
      <Card>
        <div className="flex flex-wrap items-center gap-6">
          <span className="text-[52px] font-bold leading-none tracking-tight">{n} : {d}</span>
          <span className="max-w-xl">
            {n} equity share{s(n)} of <b>{a.name}</b> (₹{a.faceValue} each) for every {d} equity share{s(d)} of <b>{b.name}</b> (₹{b.faceValue} each). Fractions are consolidated and sold by a trustee.
          </span>
        </div>
        <p className="mt-3.5 text-[13px] text-zinc-500">Computed {fmt(valueB)} / {fmt(valueA)} = {r.toFixed(4)} · {n}:{d} = {(n / d).toFixed(4)}</p>
      </Card>
      <Card>
        <h2 className="text-lg font-bold">Range across weight scenarios: {lo.toFixed(4)} to {hi.toFixed(4)}</h2>
        <div className="relative mx-1.5 mb-2 mt-8 h-2.5 rounded-full bg-gradient-to-r from-zinc-200 to-zinc-400" role="img" aria-label={`Ratio range from ${lo.toFixed(4)} to ${hi.toFixed(4)}`}>
          {rows.filter((x) => x.r !== null).map((x) => (
            <i key={x.name} className="absolute -top-[7px] h-6 w-[3px] rounded bg-zinc-900" style={{ left: `calc(${pos(x.r as number)}% - 1px)` }}>
              {x.approved && <span className="absolute -top-5 left-1/2 -translate-x-1/2 whitespace-nowrap text-xs font-semibold not-italic">▲ approved</span>}
            </i>
          ))}
        </div>
        <div className="flex justify-between text-[12.5px] text-zinc-500"><span>{lo.toFixed(4)}</span><span>{hi.toFixed(4)}</span></div>
        <div className="mt-4">
          <TableWrap>
            <thead>
              <tr>
                <th className={th}>Weight set</th>
                <th className={th}>{a.short}: Market / CCM / DCF / ECV / NAV</th>
                <th className={th}>{b.short}: Market / CCM / DCF / ECV / NAV</th>
                <th className={`${th} ${num}`}>Shares of A per share of B</th>
                <th className={`${th} ${num}`}>As 1000 : N</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((x) => (
                <tr key={x.name} className={x.approved ? "bg-zinc-50 font-semibold" : ""}>
                  <td className={td}>{x.name}</td><td className={td}>{ws(x.wa)}</td><td className={td}>{ws(x.wb)}</td>
                  <td className={`${td} ${num}`}>{x.r === null ? "not computable" : x.r.toFixed(4)}</td>
                  <td className={`${td} ${num}`}>{x.r === null ? "—" : ratioPer1000(x.r).join(" : ")}</td>
                </tr>
              ))}
            </tbody>
          </TableWrap>
        </div>
      </Card>
      <Card id="review">
        <Actions>
          <h2 className="text-lg font-bold">AI fairness review</h2>
          <Pill tone={verdictTone(review.verdict)}>{review.verdict} · confidence {review.confidence}</Pill>
        </Actions>
        <p className="my-3 text-[13px] text-zinc-500">
          Supports the Registered Valuer, the Audit Committee and the merchant banker. It is not the statutory fairness opinion, which must come from a SEBI-registered merchant banker. It updates whenever the weights change.
        </p>
        <TableWrap>
          <thead><tr><th className={`${th} w-[90px]`}>Severity</th><th className={th}>Check and finding</th></tr></thead>
          <tbody>
            {review.findings.map((f) => (
              <tr key={f.title + f.detail}>
                <td className={`${td} font-semibold ${severityTone[f.severity]}`}>{severityLabel[f.severity]}</td>
                <td className={td}><b>{f.title}</b><div className="text-[13px] text-zinc-500">{f.detail}</div></td>
              </tr>
            ))}
          </tbody>
        </TableWrap>
        {review.questions.length > 0 && (
          <>
            <h3 className="mt-4 font-bold">Questions for the Registered Valuer</h3>
            <ol className="mt-1 list-decimal pl-5 text-sm">{review.questions.map((q) => <li key={q}>{q}</li>)}</ol>
          </>
        )}
      </Card>
      <Actions>
        <Button to={`/run/${run.id}/weights`} secondary>← Change weights</Button>
        <Button to={`/run/${run.id}/signoff`}>Complete report details →</Button>
      </Actions>
    </Layout>
  );
}
