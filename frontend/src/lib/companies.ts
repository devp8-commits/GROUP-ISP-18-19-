// The company inputs a run works with: the sample companies plus any corrections a person made on the
// Checks and values screen. Every screen reads its numbers through here, so a correction flows through
// the checks, weights, ratio, fairness review and report.
import { SAMPLE } from "../data/sample";
import { METHODS, METHOD_NAMES } from "./finance";
import type { Company, CompanyPatch, Run, Slot } from "./types";

export function applyPatch(c: Company, p?: CompanyPatch): Company {
  if (!p) return c;
  const { values, ...fields } = p;
  return { ...c, ...fields, values: { ...c.values, ...values } };
}

export function effectiveCompanies(run?: Run): Record<Slot, Company> {
  const base = SAMPLE.companies;
  if (!run?.patches) return base;
  return { a: applyPatch(base.a, run.patches.a), b: applyPatch(base.b, run.patches.b) };
}

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

/** The six consistency checks: [name, Alpha value, Beta value, passes or null if not applicable]. */
export function checkRows(a: Company, b: Company): [string, string, string, boolean | null][] {
  const yrs = (k: number) => (k ? `${k} years` : "no forecast");
  return [
    ["Same valuation date", a.valuationDate, b.valuationDate, a.valuationDate === b.valuationDate],
    ["Same currency and units", a.currency, b.currency, a.currency === b.currency],
    ["Same terminal growth", pct(a.terminalGrowth), pct(b.terminalGrowth), a.terminalGrowth === b.terminalGrowth],
    ["WACC gap within 3 points", pct(a.wacc), pct(b.wacc), Math.abs(a.wacc - b.wacc) <= 0.03 + 1e-9],
    ["Same forecast period", yrs(a.forecastYears), yrs(b.forecastYears), a.forecastYears && b.forecastYears ? a.forecastYears === b.forecastYears : null],
    ["WACC above terminal growth", `${pct(a.wacc)} > ${pct(a.terminalGrowth)}`, `${pct(b.wacc)} > ${pct(b.terminalGrowth)}`, a.wacc > a.terminalGrowth && b.wacc > b.terminalGrowth],
  ];
}

/**
 * Everything that needs a human to correct before the valuation can go on: failed consistency checks
 * and missing values. A missing market price is allowed (unlisted company); its weight then goes to CCM.
 */
export function checkIssues(a: Company, b: Company): string[] {
  const issues: string[] = [];
  for (const [name, x, y, ok] of checkRows(a, b)) {
    if (ok === false) issues.push(`${name}: ${a.name} ${x}, ${b.name} ${y}`);
  }
  for (const c of [a, b]) {
    for (const m of METHODS) {
      if (m !== "market" && c.values[m] === null) issues.push(`${c.name}: ${METHOD_NAMES[m]} has no value`);
    }
  }
  return issues;
}

export const checksPassed = (run: Run) => {
  const { a, b } = effectiveCompanies(run);
  return checkIssues(a, b).length === 0;
};
