import { useSyncExternalStore } from "react";
import { SAMPLE } from "../data/sample";
import { effectiveCompanies } from "../lib/companies";
import { fairnessReview, ratioPer1000, swapRatio, weightedValue } from "../lib/finance";
import type { Run } from "../lib/types";
import { getRunSync, rule83, subscribe } from "../services/finvalue";

export function useRun(id: string | undefined): Run | undefined {
  return useSyncExternalStore(subscribe, () => (id ? getRunSync(id) : undefined));
}

/** Everything the run screens show, worked out from the run's approved (or suggested) weights. */
export function derive(run: Run) {
  const { a, b } = effectiveCompanies(run);
  const valueA = weightedValue(a.values, run.weights.a);
  const valueB = weightedValue(b.values, run.weights.b);
  const r = swapRatio(valueA, valueB);
  const [n, d] = ratioPer1000(r);
  const review = fairnessReview({
    nameA: a.name, nameB: b.name, valueA, valueB, weightsB: run.weights.b,
    advice: SAMPLE.advice, weights: run.weights, engineFindings: SAMPLE.engineReview.findings,
  });
  return { a, b, valueA, valueB, r, n, d, review, report: rule83(run) };
}
