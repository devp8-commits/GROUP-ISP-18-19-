import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Layout } from "../components/Layout";
import { Actions, Button, Card, Field, PageHead, Panel, Pill, Problems, Stat, TableWrap, inputCls, num, td, th, type Tone } from "../components/ui";
import { SAMPLE } from "../data/sample";
import { effectiveCompanies } from "../lib/companies";
import { METHODS, METHOD_NAMES, SHORT_NAMES, fmt, ratioPer1000, swapRatio, weightedValue } from "../lib/finance";
import type { Company } from "../lib/types";
import type { Run, Slot, Weights } from "../lib/types";
import { approveWeights } from "../services/finvalue";

type Percents = Record<Slot, Record<string, string>>;
const toPercents = (w: Record<Slot, Weights>): Percents =>
  ({ a: Object.fromEntries(METHODS.map((m) => [m, String(Math.round(w.a[m] * 10000) / 100)])),
     b: Object.fromEntries(METHODS.map((m) => [m, String(Math.round(w.b[m] * 10000) / 100)])) });

/** Live value for one company, or null while the typed weights are incomplete. */
function live(slot: Slot, p: Percents, eff: Record<Slot, Company>) {
  const w = {} as Weights;
  let total = 0, ok = true;
  for (const m of METHODS) {
    const x = Number(p[slot][m]);
    if (p[slot][m].trim() === "" || Number.isNaN(x)) ok = false;
    w[m] = (Number.isNaN(x) ? 0 : x) / 100;
    total += Number.isNaN(x) ? 0 : x;
  }
  let value: number | null = null;
  if (ok && Math.abs(total - 100) < 1e-6) {
    try { value = weightedValue(eff[slot].values, w); } catch { value = null; }
  }
  return { total, value };
}

export default function WeightsPage({ run }: { run: Run }) {
  const nav = useNavigate();
  const [p, setP] = useState<Percents>(() => toPercents(run.weights));
  const [by, setBy] = useState(run.gate1?.by ?? run.details.valuerName ?? "");
  const [confirm, setConfirm] = useState(false);
  const [problems, setProblems] = useState<string[]>();
  const locked = !!run.gate2;
  const eff = effectiveCompanies(run);
  const la = live("a", p, eff), lb = live("b", p, eff);
  const r = la.value && lb.value ? swapRatio(la.value, lb.value) : null;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await approveWeights(run.id, { by, confirm, percents: p });
    if (res.ok) nav(`/run/${run.id}/ratio`);
    else { setProblems(res.problems); window.scrollTo({ top: 0, behavior: "smooth" }); }
  };

  const table = (slot: Slot) => {
    const c = eff[slot], ad = SAMPLE.advice[slot], l = slot === "a" ? la : lb;
    const good = Math.abs(l.total - 100) < 1e-6;
    return (
      <div key={slot}>
        <h3 className="mb-2 flex flex-wrap items-center gap-2 font-bold">{c.name} <Pill>AI confidence {ad.confidence}</Pill></h3>
        <TableWrap>
          <thead>
            <tr><th className={th}>Method · why this weight</th><th className={`${th} ${num}`}>Value</th><th className={`${th} ${num}`}>Suggested</th><th className={`${th} ${num}`}>Your weight</th></tr>
          </thead>
          <tbody>
            {METHODS.map((m) => (
              <tr key={m}>
                <td className={td}><b>{METHOD_NAMES[m]}</b><div className="mt-0.5 text-[13px] text-zinc-500">{ad.reasons[m]}</div></td>
                <td className={`${td} ${num}`}>{fmt(c.values[m])}</td>
                <td className={`${td} ${num}`}>{Math.round(ad.weights[m] * 100)}%</td>
                <td className={`${td} ${num}`}>
                  <input
                    type="number" min={0} max={100} step="any" disabled={locked}
                    aria-label={`${c.name} ${METHOD_NAMES[m]} weight %`}
                    className="w-[84px] rounded-md border border-zinc-400 px-2 py-1.5 text-right disabled:bg-zinc-100"
                    value={p[slot][m]}
                    onChange={(e) => setP({ ...p, [slot]: { ...p[slot], [m]: e.target.value } })}
                  /> %
                </td>
              </tr>
            ))}
            <tr className="bg-zinc-50 font-semibold">
              <td className={td} colSpan={3}>Total</td>
              <td className={`${td} ${num} ${good ? "text-green-700" : "text-red-700"}`}>{Math.round(l.total * 100) / 100}% {good ? "✓" : "✗"}</td>
            </tr>
          </tbody>
        </TableWrap>
      </div>
    );
  };

  const notes: { tone?: Tone; body: React.ReactNode }[] = (["a", "b"] as const).map((s) => {
    const ad = SAMPLE.advice[s];
    const split = METHODS.filter((m) => ad.weights[m] > 0).sort((x, y) => ad.weights[y] - ad.weights[x])
      .map((m) => `${SHORT_NAMES[m]} ${Math.round(ad.weights[m] * 100)}%`).join(", ");
    return { tone: ad.confidence === "High" ? "ok" : ad.confidence === "Low" ? "warn" : "plain",
             body: <><b>{eff[s].name}</b> · confidence {ad.confidence}<br />{split}</> };
  });
  const changes = (["a", "b"] as const).flatMap((s) => SAMPLE.advice[s].wouldChange.map((t) => [eff[s].short, t]));

  return (
    <Layout
      current="weights" run={run}
      aside={
        <Panel title="FinValue assistant" notes={notes}>
          {changes.length > 0 && (
            <div className="rounded-lg border border-zinc-200 bg-white px-3.5 py-3 text-[13.5px]">
              <b>What would change the suggestion</b>
              <ul className="mt-1 list-disc pl-4">{changes.map(([who, t]) => <li key={who + t} className="my-1"><b>{who}:</b> {t}</li>)}</ul>
            </div>
          )}
        </Panel>
      }
    >
      <PageHead title="Approve method weights" lead="FinValue suggests each company's weights from its facts, with the reason under each method. The Registered Valuer sets the final weights; each company's weights must add up to 100%." />
      <Problems problems={problems} />
      {run.gate1 && (
        <div className="rounded-[10px] border border-green-200 bg-green-50 px-4 py-3">
          <span className="font-semibold text-green-700">✓ Approved by {run.gate1.by} on {run.gate1.at}</span>
          {run.gate1.changed ? " · weights changed from the AI suggestion" : " · AI suggestion accepted"}
          {!locked && " · you can change and re-approve until sign-off"}
        </div>
      )}
      <form onSubmit={submit}>
        <Card gate="Gate 1 · Registered Valuer approves the weights and assumptions">
          <div className="flex flex-col gap-6">{table("a")}{table("b")}</div>
          <div className="mt-5 grid gap-3.5 sm:grid-cols-3">
            <Stat big={fmt(la.value)} label={`Relative value · ${eff.a.name}`} />
            <Stat big={fmt(lb.value)} label={`Relative value · ${eff.b.name}`} />
            <Stat big={r ? ratioPer1000(r).join(" : ") : "—"} label={<>Ratio at these weights ({r ? r.toFixed(4) : "fix the totals"})</>} />
          </div>
          <div className="max-w-md">
            <Field id="by" label="Approved by">
              <input id="by" className={inputCls} value={by} disabled={locked} onChange={(e) => setBy(e.target.value)} />
            </Field>
          </div>
          <label className="mt-3 flex items-start gap-2.5">
            <input type="checkbox" className="mt-0.5 size-[18px] flex-none" checked={confirm} disabled={locked} onChange={(e) => setConfirm(e.target.checked)} />
            <span>I approve these weights and the key assumptions (WACC, growth, forecasts, normalisation adjustments).</span>
          </label>
          <div className="mt-4">
            <Actions>
              <Button to={`/run/${run.id}/checks`} secondary>← Checks</Button>
              <div className="flex gap-2.5">
                {run.gate1 && <Button to={`/run/${run.id}/ratio`} secondary>Ratio →</Button>}
                <Button type="submit" disabled={locked}>{run.gate1 ? "Re-approve weights →" : "Approve weights →"}</Button>
              </div>
            </Actions>
          </div>
        </Card>
      </form>
    </Layout>
  );
}
