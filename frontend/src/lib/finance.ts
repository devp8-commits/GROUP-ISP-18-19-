// The small amount of arithmetic the screens need to stay live while the valuer types.
// It mirrors the FinValue Python engine (src/swap_ratio.py, src/valuer_report.py); the engine stays
// the source of the method values themselves.
import type { Advice, Confidence, Finding, Method, Values, Weights } from "./types";

export const METHODS: Method[] = ["market", "ccm", "dcf", "ecv", "nav"];

export const METHOD_NAMES: Record<Method, string> = {
  market: "Market price method (VWAP)",
  ccm: "Comparable companies method (EV/EBITDA)",
  dcf: "Discounted cash flow method",
  ecv: "Earnings capitalisation method",
  nav: "Net asset value method",
};

export const SHORT_NAMES: Record<Method, string> = {
  market: "Market", ccm: "CCM", dcf: "DCF", ecv: "ECV", nav: "NAV",
};

/** Weighted value per share. A missing market price passes its weight to CCM, as in the engine. */
export function weightedValue(values: Values, weights: Weights): number {
  const total = METHODS.reduce((s, m) => s + weights[m], 0);
  if (Math.abs(total - 1) > 1e-9) throw new Error(`Weights must add up to 100%, got ${fmtPct(total)}`);
  const eff = { ...weights };
  if (values.market === null) {
    eff.ccm += eff.market;
    eff.market = 0;
  }
  const missing = METHODS.filter((m) => eff[m] > 0 && values[m] === null);
  if (missing.length) throw new Error(`No value for ${missing.join(", ")} but it carries weight; set its weight to 0`);
  return METHODS.reduce((s, m) => s + (eff[m] > 0 ? (values[m] as number) * eff[m] : 0), 0);
}

/** Shares of the transferee (A) for each share of the transferor (B). */
export const swapRatio = (valueA: number, valueB: number) => valueB / valueA;

/** Real-practice format: one side fixed at 1000 shares. */
export function ratioPer1000(r: number): [number, number] {
  return r < 1 ? [1000, Math.round(1000 / r)] : [Math.round(r * 1000), 1000];
}

export const fmt = (x: number | null | undefined) =>
  x === null || x === undefined ? "NA" : x.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const fmtPct = (x: number) => `${Math.round(x * 1000) / 10}%`;

const LEVELS: Confidence[] = ["Low", "Medium", "High"];

/**
 * Re-checks the parts of the AI fairness review that depend on the weights, and combines them with
 * the engine's weight-independent findings. Verdict and confidence follow the engine's rules.
 */
export function fairnessReview(args: {
  nameA: string; nameB: string; valueA: number; valueB: number;
  weightsB: Weights; advice: Record<"a" | "b", Advice>; weights: Record<"a" | "b", Weights>;
  engineFindings: Finding[];
}) {
  const { nameA, nameB, valueA, valueB, weightsB, advice, weights, engineFindings } = args;
  const r = swapRatio(valueA, valueB);
  const findings: Finding[] = [
    {
      severity: "pass",
      title: "Arithmetic",
      detail: `Relative values ${fmt(valueB)} / ${fmt(valueA)} = ${r.toFixed(4)} shares of ${nameA} per share of ${nameB}; every method value is traced to the inputs in the workings.`,
    },
    ...engineFindings,
  ];
  const questions: string[] = [];
  const top = METHODS.reduce((best, m) => (weightsB[m] > weightsB[best] ? m : best), METHODS[0]);
  if (weightsB[top] >= 0.8 && top !== "market") {
    findings.push({
      severity: "major",
      title: "Relies on one method",
      detail: `${METHOD_NAMES[top]} carries ${fmtPct(weightsB[top])} of ${nameB}'s value; a 10% error in it moves the ratio by about ${fmtPct(weightsB[top] * 0.1)}.`,
    });
    questions.push(`Why is ${nameB} valued almost entirely on the ${METHOD_NAMES[top].toLowerCase()}, and how sensitive is that value?`);
  }
  for (const slot of ["a", "b"] as const) {
    const gap = Math.max(...METHODS.map((m) => Math.abs(weights[slot][m] - advice[slot].weights[m])));
    if (gap > 0.3 + 1e-9) {
      findings.push({
        severity: "minor",
        title: "Weights far from the AI suggestion",
        detail: `${slot === "a" ? nameA : nameB}: at least one method differs from the suggestion by ${Math.round(gap * 100)} points. Record the reason in section 5 of the report.`,
      });
    }
  }
  const fails = findings.filter((f) => f.severity === "fail").length;
  const majors = findings.filter((f) => f.severity === "major").length;
  const verdict = fails ? "Not fair" : majors ? "Fair with reservations" : "Fair";
  let level = 2 - Math.min(2, majors + 2 * fails);
  if (advice.a.confidence === "Low" || advice.b.confidence === "Low") level = Math.max(0, level - 1);
  return { verdict, confidence: LEVELS[level], findings, questions } as const;
}
