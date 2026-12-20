import { describe, expect, it } from "vitest";
import { SAMPLE } from "../data/sample";
import { applyPatch, checkIssues, checksPassed, effectiveCompanies } from "../lib/companies";
import type { Run } from "../lib/types";

const { a, b } = SAMPLE.companies;
const run = (patches?: Run["patches"]): Run => ({ id: "t", createdAt: "", weights: { a: SAMPLE.advice.a.weights, b: SAMPLE.advice.b.weights }, details: {}, descriptions: { a: "", b: "" }, patches });

describe("checks and values gate", () => {
  it("the sample passes every check", () => {
    expect(checkIssues(a, b)).toEqual([]);
    expect(checksPassed(run())).toBe(true);
  });

  it("a WACC gap over 3 points needs a human correction", () => {
    const bad = applyPatch(b, { wacc: 0.2 });
    const issues = checkIssues(a, bad);
    expect(issues.some((i) => i.startsWith("WACC gap within 3 points"))).toBe(true);
    expect(checksPassed(run({ b: { wacc: 0.2 } }))).toBe(false);
  });

  it("a missing value (other than an unlisted market price) needs a human correction", () => {
    const missing = applyPatch(b, { values: { ccm: null } });
    expect(checkIssues(a, missing).some((i) => i.includes("has no value"))).toBe(true);
    const unlisted = applyPatch(b, { values: { market: null } });
    expect(checkIssues(a, unlisted)).toEqual([]);
  });

  it("a correction clears the issue and the recalculated values flow through", () => {
    const r = run({ b: { wacc: 0.2 } });
    expect(checksPassed(r)).toBe(false);
    const fixed = run({ b: { wacc: 0.13 } });
    expect(checksPassed(fixed)).toBe(true);
    expect(effectiveCompanies(fixed).b.wacc).toBe(0.13);
    expect(effectiveCompanies(run()).b.wacc).toBe(b.wacc);
  });
});
