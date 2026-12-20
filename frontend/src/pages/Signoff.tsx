import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Layout } from "../components/Layout";
import { checkRows } from "../lib/companies";
import { Actions, Button, Card, Field, PageHead, Panel, Pill, Problems, inputCls, type Tone } from "../components/ui";
import { SAMPLE } from "../data/sample";
import { DETAIL_FIELDS, type DetailKey, type Run } from "../lib/types";
import { saveDetails, signOff } from "../services/finvalue";
import { derive } from "../state/useRun";

const LONG: DetailKey[] = ["otherExperts", "interestDisclosure", "inspections"];

export default function Signoff({ run }: { run: Run }) {
  const nav = useNavigate();
  const { a, b, n, d, review, report } = derive(run);
  const locked = !!run.gate2;
  const [details, setDetails] = useState<Partial<Record<DetailKey, string>>>(run.details);
  const [desc, setDesc] = useState(run.descriptions);
  const [g2, setG2] = useState({ by: run.details.valuerName ?? "", regNo: run.details.valuerRegNo ?? "", finalN: String(n), finalD: String(d), confirm: false });
  const [problems, setProblems] = useState<string[]>();
  const [saved, setSaved] = useState(false);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const { valuerName: _n, valuerRegNo: _r, ...rest } = details;
    void _n; void _r;
    const res = await saveDetails(run.id, { details: rest, descriptions: desc });
    if (res.ok) { setProblems(undefined); setSaved(true); } else setProblems(res.problems);
  };
  const sign = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await signOff(run.id, g2);
    if (res.ok) nav(`/run/${run.id}/report`);
    else { setProblems(res.problems); window.scrollTo({ top: 0, behavior: "smooth" }); }
  };

  const field = (k: DetailKey, label: string) => (
    <Field key={k} id={k} label={label}>
      {LONG.includes(k) ? (
        <textarea id={k} className={`${inputCls} min-h-16`} disabled={locked} value={details[k] ?? ""} onChange={(e) => { setSaved(false); setDetails({ ...details, [k]: e.target.value }); }} />
      ) : (
        <input id={k} className={inputCls} disabled={locked} value={details[k] ?? ""} onChange={(e) => { setSaved(false); setDetails({ ...details, [k]: e.target.value }); }} />
      )}
    </Field>
  );

  const nChecks = checkRows(a, b).filter((r) => r[3] !== null).length;
  const regGiven = !!(run.details.valuerRegNo || g2.regNo.trim());
  const checklist: { tone: Tone; body: string }[] = [
    { tone: run.gate1 ? "ok" : "warn", body: run.gate1 ? `✓ Weights approved by ${run.gate1.by}` : "○ Weights not approved yet" },
    { tone: report.todo ? "warn" : "ok", body: report.todo ? `○ ${report.todo} report item(s) to complete` : "✓ All report details filled" },
    { tone: review.verdict === "Fair" ? "ok" : "warn", body: `${review.verdict === "Fair" ? "✓" : "!"} AI fairness review: ${review.verdict}` },
    { tone: regGiven ? "ok" : "warn", body: regGiven ? "✓ IBBI registration no. given" : "○ IBBI registration no. needed" },
  ];
  const log = [
    `Inputs loaded · ${SAMPLE.sources.length} files`,
    `Consistency checks · ${nChecks} of ${nChecks} passed`,
    run.gate1 ? `Gate 1 · weights approved by ${run.gate1.by}` : "Gate 1 · waiting",
    run.gate2 ? `Gate 2 · signed off by ${run.gate2.by}` : "Gate 2 · waiting",
  ];

  return (
    <Layout
      current="signoff" run={run}
      aside={
        <>
          <Panel title="Before you sign" badge="CHECKLIST" notes={checklist} />
          <div className="rounded-xl border border-zinc-300 bg-zinc-50 p-4">
            <b className="text-[15px]">Decision log</b>
            <ul className="mt-2 text-[13.5px]">{log.map((x) => <li key={x} className="border-t border-zinc-200 py-1.5 first:border-t-0">{x}</li>)}</ul>
            <p className="mt-2 text-[13px] text-zinc-500">After sign-off the run is locked. Changing anything needs a new run.</p>
          </div>
        </>
      }
    >
      <PageHead title="Report details and sign-off" lead="These items can't come from the files. Sign-off unlocks when nothing in the report is left to complete." />
      <Problems problems={problems} />
      <form onSubmit={save}>
        <Card>
          <Actions>
            <h2 className="text-lg font-bold">Rule 8(3) details</h2>
            <Pill tone={report.covered === 12 ? "ok" : "warn"}>{report.covered} of 12 Rule 8(3) items covered</Pill>
          </Actions>
          <div className="grid gap-x-5 md:grid-cols-2">
            <div>
              {(["a", "b"] as const).map((s) => (
                <Field key={s} id={`desc_${s}`} label={`Business description · ${SAMPLE.companies[s].name}`}>
                  <textarea id={`desc_${s}`} className={`${inputCls} min-h-16`} disabled={locked} value={desc[s]} onChange={(e) => { setSaved(false); setDesc({ ...desc, [s]: e.target.value }); }} />
                </Field>
              ))}
              {DETAIL_FIELDS.slice(2, 4).map(([k, l]) => field(k, l))}
            </div>
            <div>{DETAIL_FIELDS.slice(4).map(([k, l]) => field(k, l))}</div>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <Button type="submit" secondary disabled={locked}>Save details</Button>
            <span className="text-[13px] text-zinc-500">{saved ? "Saved. " : ""}{report.todo} item(s) in the report still say [TO COMPLETE].</span>
          </div>
        </Card>
      </form>
      <Card gate="Gate 2 · Registered Valuer signs off" id="gate2">
        {run.gate2 ? (
          <div className="flex flex-col items-start gap-3">
            <p className="font-semibold text-green-700">
              ✓ Signed off by {run.gate2.by} ({run.gate2.regNo}) on {run.gate2.at}: {run.gate2.finalN} shares of {a.name} for every {run.gate2.finalD} shares of {b.name}
            </p>
            <Button to={`/run/${run.id}/report`}>Open the final report →</Button>
          </div>
        ) : (
          <form onSubmit={sign}>
            <div className="grid gap-x-5 md:grid-cols-2">
              <Field id="s_by" label="Registered Valuer name"><input id="s_by" className={inputCls} value={g2.by} onChange={(e) => setG2({ ...g2, by: e.target.value })} /></Field>
              <Field id="s_reg" label="IBBI registration no."><input id="s_reg" className={inputCls} value={g2.regNo} onChange={(e) => setG2({ ...g2, regNo: e.target.value })} /></Field>
            </div>
            <div className="mb-1.5 mt-3 text-sm font-medium">Final ratio</div>
            <div className="flex flex-wrap items-center gap-2.5">
              <input aria-label={`Shares of ${a.name}`} type="number" min={1} className={`${inputCls} !w-28`} value={g2.finalN} onChange={(e) => setG2({ ...g2, finalN: e.target.value })} />
              <span>shares of {a.short} for every</span>
              <input aria-label={`Shares of ${b.name}`} type="number" min={1} className={`${inputCls} !w-28`} value={g2.finalD} onChange={(e) => setG2({ ...g2, finalD: e.target.value })} />
              <span>shares of {b.short}</span>
            </div>
            <label className="mt-3 flex items-start gap-2.5">
              <input type="checkbox" className="mt-0.5 size-[18px] flex-none" checked={g2.confirm} onChange={(e) => setG2({ ...g2, confirm: e.target.checked })} />
              <span>I have reviewed the draft report and sign off this ratio.</span>
            </label>
            <div className="mt-4">
              <Actions>
                <Button to={`/run/${run.id}/ratio`} secondary>← Ratio</Button>
                <Button type="submit">Sign off and open report →</Button>
              </Actions>
            </div>
          </form>
        )}
      </Card>
    </Layout>
  );
}
