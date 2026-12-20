import { useState } from "react";
import { Layout } from "../components/Layout";
import { Actions, Button, Card, Field, PageHead, Panel, Problems, Stat, TableWrap, inputCls, num, td, th, type Tone } from "../components/ui";
import { checkIssues, checkRows, effectiveCompanies } from "../lib/companies";
import { METHODS, METHOD_NAMES, fmt } from "../lib/finance";
import type { Company, CompanyPatch, Run, Slot } from "../lib/types";
import { saveCorrections } from "../services/finvalue";

export { checkRows };

type Draft = {
  valuationDate: string;
  currency: string;
  wacc: string;
  terminalGrowth: string;
  forecastYears: string;
  values: Record<string, string>;
};

/** The current inputs as text, for the correction form. */
const draftOf = (c: Company): Draft => ({
  valuationDate: c.valuationDate,
  currency: c.currency,
  wacc: (c.wacc * 100).toFixed(2),
  terminalGrowth: (c.terminalGrowth * 100).toFixed(2),
  forecastYears: String(c.forecastYears),
  values: Object.fromEntries(METHODS.map((m) => [m, c.values[m] === null ? "" : (c.values[m] as number).toFixed(2)])),
});

/** Turns the text the person typed into the fields that changed. Returns problems instead of guessing. */
function patchFrom(initial: Draft, now: Draft, name: string): { patch?: CompanyPatch; problems: string[] } {
  const p: CompanyPatch = {};
  const problems: string[] = [];
  if (now.valuationDate !== initial.valuationDate) p.valuationDate = now.valuationDate.trim();
  if (now.currency !== initial.currency) p.currency = now.currency.trim();
  const num_ = (s: string, label: string): number | undefined => {
    const x = Number(s.trim());
    if (s.trim() === "" || Number.isNaN(x)) { problems.push(`${name}: ${label} must be a number`); return undefined; }
    return x;
  };
  if (now.wacc !== initial.wacc) { const x = num_(now.wacc, "WACC"); if (x !== undefined) p.wacc = x / 100; }
  if (now.terminalGrowth !== initial.terminalGrowth) { const x = num_(now.terminalGrowth, "terminal growth"); if (x !== undefined) p.terminalGrowth = x / 100; }
  if (now.forecastYears !== initial.forecastYears) { const x = num_(now.forecastYears, "forecast years"); if (x !== undefined) p.forecastYears = x; }
  const values: Partial<Record<string, number | null>> = {};
  for (const m of METHODS) {
    const s = now.values[m] ?? "";
    if (s === (initial.values[m] ?? "") || s.trim() === "") continue; // blank keeps the current value
    const x = Number(s.trim());
    if (Number.isNaN(x)) problems.push(`${name}: ${METHOD_NAMES[m]} must be a number, or left blank`);
    else values[m] = x;
  }
  if (Object.keys(values).length) p.values = values as CompanyPatch["values"];
  const changed = Object.keys(p).length > 0;
  return { patch: changed ? p : undefined, problems };
}

function CorrectionForm({ run, a, b }: { run: Run; a: Company; b: Company }) {
  const locked = !!run.gate1 || !!run.gate2;
  const initial = { a: draftOf(a), b: draftOf(b) };
  const [draft, setDraft] = useState(initial);
  const [by, setBy] = useState("");
  const [reason, setReason] = useState("");
  const [problems, setProblems] = useState<string[]>();

  const set = (s: Slot, key: keyof Draft, value: string) => setDraft((d) => ({ ...d, [s]: { ...d[s], [key]: value } }));
  const setValue = (s: Slot, m: string, value: string) => setDraft((d) => ({ ...d, [s]: { ...d[s], values: { ...d[s].values, [m]: value } } }));

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const found: string[] = [];
    const patches: Partial<Record<Slot, CompanyPatch>> = {};
    for (const [s, c] of [["a", a], ["b", b]] as const) {
      const { patch, problems: ps } = patchFrom(initial[s], draft[s], c.name);
      found.push(...ps);
      if (patch) patches[s] = patch;
    }
    if (found.length) { setProblems(found); return; }
    const res = await saveCorrections(run.id, { by, reason, patches });
    if (res.ok) setProblems(undefined);
    else setProblems(res.problems);
  };

  const field = (s: Slot, label: string, key: keyof Omit<Draft, "values">, type = "text") => (
    <Field id={`${s}-${key}`} label={label}>
      <input id={`${s}-${key}`} type={type} step="any" className={inputCls} disabled={locked} value={draft[s][key]} onChange={(e) => set(s, key, e.target.value)} />
    </Field>
  );

  return (
    <form onSubmit={save} noValidate className="flex flex-col gap-4">
      {(["a", "b"] as const).map((s) => {
        const c = s === "a" ? a : b;
        return (
          <div key={s} className="rounded-lg border border-zinc-300 p-4">
            <h3 className="font-bold">{c.name}</h3>
            <div className="grid gap-x-5 md:grid-cols-3">
              {field(s, "Valuation date (YYYY-MM-DD)", "valuationDate")}
              {field(s, "Currency and units", "currency")}
              {field(s, "Forecast years", "forecastYears", "number")}
              {field(s, "WACC (%)", "wacc", "number")}
              {field(s, "Terminal growth (%)", "terminalGrowth", "number")}
            </div>
            <div className="mt-4 text-[13px] font-semibold text-zinc-600">Value per share (INR) · leave blank to keep the current value</div>
            <div className="mt-2 grid gap-x-5 md:grid-cols-3">
              {METHODS.map((m) => (
                <Field key={m} id={`${s}-${m}`} label={<>{METHOD_NAMES[m]}{c.values[m] === null ? <span className="ml-1 font-normal text-red-700">· missing</span> : null}</>}>
                  <input id={`${s}-${m}`} type="number" step="any" className={inputCls} disabled={locked} placeholder={c.values[m] === null ? "Enter a value" : fmt(c.values[m])} value={draft[s].values[m] ?? ""} onChange={(e) => setValue(s, m, e.target.value)} />
                </Field>
              ))}
            </div>
          </div>
        );
      })}
      <div className="grid gap-x-5 md:grid-cols-2">
        <Field id="corr-by" label="Corrected by">
          <input id="corr-by" className={inputCls} disabled={locked} value={by} onChange={(e) => setBy(e.target.value)} placeholder="Name of the person making the change" />
        </Field>
        <Field id="corr-reason" label="Why it is being corrected">
          <input id="corr-reason" className={inputCls} disabled={locked} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. WACC taken from the valuation report" />
        </Field>
      </div>
      {locked ? (
        <p className="text-[13px] text-zinc-600">The weights are approved, so the inputs are locked. Start a new run to change them.</p>
      ) : (
        <div><Problems problems={problems} /></div>
      )}
      {!locked && (
        <Actions>
          <span className="text-[13px] text-zinc-500">Saving recalculates the checks, values, weights and ratio from the corrected inputs.</span>
          <Button type="submit">Save correction and recalculate</Button>
        </Actions>
      )}
    </form>
  );
}

export default function Checks({ run }: { run: Run }) {
  const { a, b } = effectiveCompanies(run);
  const rows = checkRows(a, b);
  const applicable = rows.filter((r) => r[3] !== null);
  const issues = checkIssues(a, b);
  const count = (c: Company) => METHODS.filter((m) => c.values[m] !== null).length;
  const held = issues.length > 0;

  const notes: { tone?: Tone; body: React.ReactNode }[] = [
    held
      ? { tone: "bad", body: `${issues.length} issue(s) need a human check. The later steps stay locked until each one is corrected below.` }
      : { tone: "ok", body: `All ${applicable.length} applicable checks pass. The WACC gap is ${(Math.abs(a.wacc - b.wacc) * 100).toFixed(1)} points, within the 3-point limit.` },
  ];
  for (const c of [a, b]) {
    const got = METHODS.filter((m) => c.values[m] !== null);
    if (!got.length) continue;
    const hi = got.reduce((x, m) => ((c.values[m] as number) > (c.values[x] as number) ? m : x));
    const lo = got.reduce((x, m) => ((c.values[m] as number) < (c.values[x] as number) ? m : x));
    const spread = (c.values[hi] as number) / (c.values[lo] as number);
    notes.push({
      tone: spread > 2 ? "warn" : "plain",
      body: <><b>{c.name}:</b> {METHOD_NAMES[hi]} gives the highest value ({fmt(c.values[hi])}), {METHOD_NAMES[lo]} the lowest ({fmt(c.values[lo])}), a {spread.toFixed(1)}× spread.</>,
    });
  }

  return (
    <Layout current="checks" run={run} aside={<Panel title="FinValue assistant" notes={notes} />}>
      <PageHead title="Checks and values" lead="Both valuations must use matching assumptions. Every value traces back to its workings. Anything that fails needs a person to check the data and correct it before the valuation can go on." />
      <div className="grid gap-3.5 sm:grid-cols-3">
        <Stat big={`${applicable.length - applicable.filter((r) => r[3] === false).length} / ${applicable.length}`} label="checks passed" />
        <Stat big={`${count(a)} · ${count(b)}`} label={`methods with a value (${a.short} · ${b.short})`} />
        <Stat big={issues.length} label="issues to resolve" tone={held ? "bad" : undefined} />
      </div>

      {held ? (
        <div role="alert" className="rounded-[10px] border border-red-700 bg-red-50 px-[18px] py-3.5">
          <strong>Human check needed · the steps after this are locked</strong>
          <ul className="mt-1 list-disc pl-5">{issues.map((i) => <li key={i} className="my-1">{i}</li>)}</ul>
          <p className="mt-2 text-[13px]">Correct the data in the form below (more or missing data, or a changed figure). Saving recalculates everything; once the checks pass, the weights step opens and the work resumes from here.</p>
        </div>
      ) : (
        <p className="font-semibold text-green-700">✓ All consistency checks passed</p>
      )}

      <TableWrap>
        <thead><tr><th className={th}>Consistency check</th><th className={th}>{a.name}</th><th className={th}>{b.name}</th><th className={th}>Result</th></tr></thead>
        <tbody>
          {rows.map(([t, x, y, ok]) => (
            <tr key={t}>
              <td className={td}>{t}</td><td className={td}>{x}</td><td className={td}>{y}</td>
              <td className={td}>{ok === null ? <span className="text-zinc-500">— not checked</span> : ok ? <span className="font-semibold text-green-700">✓ Pass</span> : <span className="font-semibold text-red-700">✗ Fail</span>}</td>
            </tr>
          ))}
        </tbody>
      </TableWrap>
      <TableWrap>
        <thead><tr><th className={th}>Value per share (INR)</th><th className={`${th} ${num}`}>{a.name}</th><th className={`${th} ${num}`}>{b.name}</th></tr></thead>
        <tbody>
          {METHODS.map((m) => (
            <tr key={m}>
              <td className={td}>{METHOD_NAMES[m]}</td>
              <td className={`${td} ${num} ${a.values[m] === null && m !== "market" ? "text-red-700" : ""}`}>{fmt(a.values[m])}</td>
              <td className={`${td} ${num} ${b.values[m] === null && m !== "market" ? "text-red-700" : ""}`}>{fmt(b.values[m])}</td>
            </tr>
          ))}
        </tbody>
      </TableWrap>

      <Card gate={held ? "Human check · correct the data" : undefined} className={held ? "" : "bg-zinc-50"}>
        <h2 className="text-lg font-bold">{held ? "Correct the data" : "Corrections (optional)"}</h2>
        <p className="mb-4 text-[13px] text-zinc-500">Change a figure, fill in a missing one, or add data the check needs. Each save is logged with who changed it and why.</p>
        <CorrectionForm key={run.corrections?.length ?? 0} run={run} a={a} b={b} />
      </Card>

      {run.corrections?.length ? (
        <Card className="bg-zinc-50">
          <h2 className="mb-2 text-lg font-bold">Correction log</h2>
          <ul className="space-y-3 text-[13px]">
            {run.corrections.map((c, i) => (
              <li key={i} className="rounded-md border border-zinc-200 bg-white p-3">
                <div className="font-semibold">{c.at} · {c.by}</div>
                <div className="text-zinc-600">{c.reason}</div>
                <ul className="mt-1 list-disc pl-5">{c.changes.map((x) => <li key={x}>{x}</li>)}</ul>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}

      {[a, b].map((c) => (
        <Card key={c.slot} className="bg-zinc-50">
          <h3 className="mb-2 font-bold">Market price data · {c.name}</h3>
          <ul className="list-disc space-y-1 pl-5 text-[13px]">{c.marketNotes.map((n) => <li key={n}>{n}</li>)}</ul>
        </Card>
      ))}
      <details className="rounded-[10px] border border-zinc-300 bg-zinc-50 p-5">
        <summary className="cursor-pointer font-medium">Workings: how each value was worked out</summary>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-[13px]">
          {[a, b].flatMap((c) => METHODS.map((m) => <li key={c.slot + m}><b>{c.name}, {METHOD_NAMES[m]}:</b> {c.workings[m]}</li>))}
        </ul>
      </details>
      <Actions>
        <Button to={run.caseId ? `/case/${run.caseId}` : "/cases"} secondary>← Case file</Button>
        {held ? <Button disabled>Review weights · fix the checks first</Button> : <Button to={`/run/${run.id}/weights`}>Review weights →</Button>}
      </Actions>
    </Layout>
  );
}
