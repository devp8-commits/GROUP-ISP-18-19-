// All data access goes through this module. Today it serves the sample run and keeps state in
// localStorage; later each function can call the FinValue Python server instead, without the
// screens changing. Rules mirror the engine's gates (app.py: approve_weights, sign_off).
import { SAMPLE } from "../data/sample";
import { checkIssues, effectiveCompanies } from "../lib/companies";
import { METHODS, METHOD_NAMES, weightedValue } from "../lib/finance";
import { DETAIL_FIELDS, type Company, type CompanyPatch, type DetailKey, type Run, type Slot, type Weights } from "../lib/types";

const KEY = "finvalue.runs.v1";
type Listener = () => void;
const listeners = new Set<Listener>();

function readAll(): Record<string, Run> {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}
function writeAll(runs: Record<string, Run>) {
  try {
    localStorage.setItem(KEY, JSON.stringify(runs));
  } catch {
    /* storage unavailable: state lives only in memory for this visit */
  }
  memory = runs;
  listeners.forEach((l) => l());
}
let memory: Record<string, Run> = readAll();

export function subscribe(l: Listener) {
  listeners.add(l);
  return () => listeners.delete(l);
}

const now = () => {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
};

export type Result = { ok: true } | { ok: false; problems: string[] };

/** Starts a run with the sample companies. Weights are pre-filled with the AI suggestion. */
export async function runSample(caseId?: string): Promise<string> {
  const id = Math.random().toString(16).slice(2, 14).padEnd(12, "0");
  const run: Run = {
    id,
    createdAt: now(),
    ...(caseId ? { caseId } : {}),
    weights: { a: { ...SAMPLE.advice.a.weights }, b: { ...SAMPLE.advice.b.weights } },
    details: {},
    descriptions: { a: SAMPLE.companies.a.description, b: SAMPLE.companies.b.description },
  };
  writeAll({ ...memory, [id]: run });
  return id;
}

export function getRunSync(id: string): Run | undefined {
  return memory[id];
}
export async function getRun(id: string): Promise<Run | undefined> {
  return memory[id];
}

function update(id: string, change: (r: Run) => Run) {
  const run = memory[id];
  if (!run) throw new Error("Unknown run");
  writeAll({ ...memory, [id]: change(run) });
}

const locked = (run: Run): Result | null =>
  run.gate2 ? { ok: false, problems: ["This valuation is signed off and can no longer be changed. Start a new run."] } : null;

/** Gate 1. Weights are percentages as typed by the valuer. */
export async function approveWeights(
  id: string,
  input: { by: string; confirm: boolean; percents: Record<Slot, Record<string, string>> },
): Promise<Result> {
  const run = memory[id];
  const lock = locked(run);
  if (lock) return lock;
  const problems: string[] = [];
  const eff = effectiveCompanies(run);
  const issues = checkIssues(eff.a, eff.b);
  if (issues.length) problems.push(`${issues.length} check(s) still need a correction. Fix them on Checks and values first`);
  if (!input.by.trim()) problems.push("Enter the name of the person approving");
  if (!input.confirm) problems.push("Tick the box to approve the weights and key assumptions");
  const parsed = { a: {}, b: {} } as Record<Slot, Weights>;
  for (const slot of ["a", "b"] as const) {
    const name = eff[slot].name;
    let bad = false;
    for (const m of METHODS) {
      const raw = (input.percents[slot][m] ?? "").trim().replace(/%$/, "");
      const x = Number(raw);
      if (raw === "" || Number.isNaN(x)) {
        problems.push(`${name}: ${METHOD_NAMES[m]} weight is not a number`);
        bad = true;
      } else if (x < 0) {
        problems.push(`${name}: ${METHOD_NAMES[m]} weight cannot be negative`);
        bad = true;
      }
      parsed[slot][m] = x / 100;
    }
    const total = METHODS.reduce((s, m) => s + parsed[slot][m], 0);
    if (!bad && Math.abs(total - 1) > 1e-6) {
      problems.push(`${name}: weights add up to ${Math.round(total * 1000) / 10}%; they must add up to 100%`);
    } else if (!bad) {
      try {
        weightedValue(eff[slot].values, parsed[slot]);
      } catch (e) {
        problems.push(`${name}: ${(e as Error).message}`);
      }
    }
  }
  if (problems.length) return { ok: false, problems };
  const changed = (["a", "b"] as const).some((s) =>
    METHODS.some((m) => Math.abs(parsed[s][m] - SAMPLE.advice[s].weights[m]) > 1e-9),
  );
  update(id, (r) => ({ ...r, weights: parsed, gate1: { by: input.by.trim(), at: now(), changed } }));
  return { ok: true };
}

export async function saveDetails(
  id: string,
  input: { details: Partial<Record<DetailKey, string>>; descriptions: Record<Slot, string> },
): Promise<Result> {
  const lock = locked(memory[id]);
  if (lock) return lock;
  const details: Partial<Record<DetailKey, string>> = { ...memory[id].details };
  for (const [k] of DETAIL_FIELDS) {
    if (k in input.details) {
      const v = (input.details[k] ?? "").trim();
      if (v) details[k] = v;
      else delete details[k];
    }
  }
  update(id, (r) => ({ ...r, details, descriptions: { a: input.descriptions.a.trim(), b: input.descriptions.b.trim() } }));
  return { ok: true };
}

/** Rule 8(3) items of the Companies (Registered Valuers and Valuation) Rules, 2017 and what covers them. */
export function rule83(run: Run, override?: Partial<Record<DetailKey, string>>) {
  const d = { ...run.details, ...override };
  const has = (...k: DetailKey[]) => k.every((x) => (d[x] ?? "").trim() !== "");
  const items: [string, boolean][] = [
    ["Background of the valuer and the appointing authority", has("valuerName", "valuerRegNo", "appointingAuthority")],
    ["Disclosure of interest or conflict", has("interestDisclosure")],
    ["Date of appointment, valuation date and date of report", has("appointmentDate")],
    ["Purpose of valuation", true],
    ["Identity of any other experts and the extent of reliance", has("otherExperts")],
    ["Nature and sources of information used", true],
    ["Procedures adopted and valuation standards followed", true],
    ["Restrictions on use of the report", true],
    ["Major factors that influenced the valuation", true],
    ["Conclusion", true],
    ["Caveats, limitations and disclaimers", true],
    ["Inspections and investigations undertaken", has("inspections")],
  ];
  const todo = DETAIL_FIELDS.filter(([k]) => !(d[k] ?? "").trim()).length
    + (["a", "b"] as const).filter((s) => !run.descriptions[s].trim()).length;
  return { items, covered: items.filter(([, ok]) => ok).length, todo };
}

/** Gate 2. Needs gate 1 and a complete report. */
export async function signOff(
  id: string,
  input: { by: string; regNo: string; finalN: string; finalD: string; confirm: boolean },
): Promise<Result> {
  const run = memory[id];
  const lock = locked(run);
  if (lock) return lock;
  if (!run.gate1) return { ok: false, problems: ["Approve the weights and assumptions first"] };
  const problems: string[] = [];
  if (!input.by.trim()) problems.push("Enter the Registered Valuer's name");
  if (!input.regNo.trim()) problems.push("Enter the IBBI registration number");
  const n = Number(input.finalN), d = Number(input.finalD);
  if (!Number.isInteger(n) || !Number.isInteger(d) || n < 1 || d < 1) {
    problems.push("Final ratio must be two whole numbers, e.g. 1000 and 1463");
  }
  if (!input.confirm) problems.push("Tick the box to confirm you have reviewed the draft");
  const { todo } = rule83(run, { valuerName: input.by, valuerRegNo: input.regNo });
  if (todo) problems.push(`The report still has ${todo} [TO COMPLETE] item(s). Fill them under 'Rule 8(3) details' first`);
  if (problems.length) return { ok: false, problems };
  update(id, (r) => ({
    ...r,
    details: { ...r.details, valuerName: input.by.trim(), valuerRegNo: input.regNo.trim() },
    gate2: { by: input.by.trim(), regNo: input.regNo.trim(), at: now(), finalN: n, finalD: d },
  }));
  return { ok: true };
}

const CHECK_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** Human-readable differences between two sets of company inputs. */
function describeChanges(before: Record<Slot, Company>, after: Record<Slot, Company>): string[] {
  const out: string[] = [];
  const pct = (x: number) => `${(x * 100).toFixed(1)}%`;
  for (const s of ["a", "b"] as const) {
    const x = before[s], y = after[s], n = y.name;
    if (x.valuationDate !== y.valuationDate) out.push(`${n}: valuation date ${x.valuationDate} → ${y.valuationDate}`);
    if (x.currency !== y.currency) out.push(`${n}: currency ${x.currency} → ${y.currency}`);
    if (x.wacc !== y.wacc) out.push(`${n}: WACC ${pct(x.wacc)} → ${pct(y.wacc)}`);
    if (x.terminalGrowth !== y.terminalGrowth) out.push(`${n}: terminal growth ${pct(x.terminalGrowth)} → ${pct(y.terminalGrowth)}`);
    if (x.forecastYears !== y.forecastYears) out.push(`${n}: forecast years ${x.forecastYears} → ${y.forecastYears}`);
    for (const m of METHODS) {
      if (x.values[m] !== y.values[m]) out.push(`${n}: ${METHOD_NAMES[m]} ${fmtValue(x.values[m])} → ${fmtValue(y.values[m])}`);
    }
  }
  return out;
}
const fmtValue = (v: number | null) => (v === null ? "none" : v.toFixed(2));

/** Checks one company's corrected inputs. Returns problems for the person to fix. */
function checkPatch(name: string, p: CompanyPatch): string[] {
  const out: string[] = [];
  if (p.valuationDate !== undefined && !CHECK_DATE.test(p.valuationDate)) out.push(`${name}: valuation date must be YYYY-MM-DD`);
  if (p.currency !== undefined && !p.currency.trim()) out.push(`${name}: currency cannot be empty`);
  if (p.wacc !== undefined && !(p.wacc > 0 && p.wacc < 1)) out.push(`${name}: WACC must be between 0% and 100%`);
  if (p.terminalGrowth !== undefined && !(p.terminalGrowth > -1 && p.terminalGrowth < 1)) out.push(`${name}: terminal growth must be between -100% and 100%`);
  if (p.forecastYears !== undefined && !(Number.isInteger(p.forecastYears) && p.forecastYears >= 0 && p.forecastYears <= 50)) out.push(`${name}: forecast years must be a whole number from 0 to 50`);
  for (const [m, v] of Object.entries(p.values ?? {})) {
    if (v !== null && v !== undefined && !(Number.isFinite(v) && v >= 0)) out.push(`${name}: ${METHOD_NAMES[m as keyof typeof METHOD_NAMES]} must be a number of 0 or more`);
  }
  return out;
}

/**
 * Human correction on the Checks and values screen. Saves the corrected inputs, logs who changed what
 * and why, and the screens recalculate from the corrected numbers. Not allowed once weights are approved.
 */
export async function saveCorrections(
  id: string,
  input: { by: string; reason: string; patches: Partial<Record<Slot, CompanyPatch>> },
): Promise<Result> {
  const run = memory[id];
  const lock = locked(run);
  if (lock) return lock;
  const problems: string[] = [];
  if (run.gate1) problems.push("The weights are already approved, so the inputs are locked. Start a new run to change them");
  if (!input.by.trim()) problems.push("Enter the name of the person making the correction");
  if (!input.reason.trim()) problems.push("Say why the data is being corrected");
  const merged: Partial<Record<Slot, CompanyPatch>> = { ...run.patches };
  for (const s of ["a", "b"] as const) {
    const p = input.patches[s];
    if (!p) continue;
    merged[s] = { ...run.patches?.[s], ...p, values: { ...run.patches?.[s]?.values, ...p.values } };
    problems.push(...checkPatch(SAMPLE.companies[s].name, p));
  }
  const before = effectiveCompanies(run);
  const after = effectiveCompanies({ ...run, patches: merged });
  const changes = describeChanges(before, after);
  if (!changes.length) problems.push("No values were changed. Change at least one value, or go on to the weights");
  if (problems.length) return { ok: false, problems };
  update(id, (r) => ({
    ...r,
    patches: merged,
    corrections: [...(r.corrections ?? []), { at: now(), by: input.by.trim(), reason: input.reason.trim(), changes }],
  }));
  return { ok: true };
}
