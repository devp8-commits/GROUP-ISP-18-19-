import { SAMPLE } from "../data/sample";
import { fairnessReview, ratioPer1000, swapRatio, weightedValue } from "../lib/finance";
import { words } from "../pages/Report";
import { approveWeights, getRunSync, rule83, runSample, saveDetails, signOff } from "../services/finvalue";

const { a, b } = SAMPLE.companies;
const pct = (w: Record<string, number>) => Object.fromEntries(Object.entries(w).map(([k, v]) => [k, String(v * 100)]));

describe("engine arithmetic", () => {
  it("matches the Python engine on the sample (1000 : 1463)", () => {
    const va = weightedValue(a.values, SAMPLE.advice.a.weights);
    const vb = weightedValue(b.values, SAMPLE.advice.b.weights);
    expect(va).toBeCloseTo(472.0, 2);
    expect(vb).toBeCloseTo(322.67, 2);
    const r = swapRatio(va, vb);
    expect(r).toBeCloseTo(0.6836, 4);
    expect(ratioPer1000(r)).toEqual([1000, 1463]);
  });
  it("matches the engine's weight scenarios", () => {
    const r = (k: string) => swapRatio(weightedValue(a.values, SAMPLE.scenarios[k]), weightedValue(b.values, SAMPLE.scenarios[k]));
    expect(r("equal")).toBeCloseTo(0.6699, 4);
    expect(r("market_heavy")).toBeCloseTo(0.6945, 4);
    expect(r("dcf_heavy")).toBeCloseTo(0.6483, 4);
  });
  it("moves a missing market price's weight to CCM and refuses weight on a missing value", () => {
    const vals = { ...a.values, market: null };
    const w = { market: 0.5, ccm: 0.5, dcf: 0, ecv: 0, nav: 0 };
    expect(weightedValue(vals, w)).toBeCloseTo(a.values.ccm as number, 6);
    expect(() => weightedValue({ ...vals, dcf: null }, { ...w, ccm: 0.4, dcf: 0.1 })).toThrow(/dcf/);
    expect(() => weightedValue(a.values, { ...w, nav: 0.1 })).toThrow(/100%/);
  });
  it("states ratios above 1 with the transferor side fixed at 1000", () => {
    expect(ratioPer1000(1.5)).toEqual([1500, 1000]);
  });
});

describe("AI fairness review rules", () => {
  const base = { nameA: a.name, nameB: b.name, advice: SAMPLE.advice, engineFindings: SAMPLE.engineReview.findings };
  it("is Fair with High confidence at the suggested weights", () => {
    const rv = fairnessReview({ ...base, valueA: 472, valueB: 322.67, weightsB: SAMPLE.advice.b.weights, weights: { a: SAMPLE.advice.a.weights, b: SAMPLE.advice.b.weights } });
    expect(rv.verdict).toBe("Fair");
    expect(rv.confidence).toBe("High");
  });
  it("flags reliance on one method and far-from-suggestion weights", () => {
    const wb = { market: 0, ccm: 0, dcf: 0.9, ecv: 0.1, nav: 0 };
    const rv = fairnessReview({ ...base, valueA: 472, valueB: 360, weightsB: wb, weights: { a: SAMPLE.advice.a.weights, b: wb } });
    expect(rv.verdict).toBe("Fair with reservations");
    expect(rv.confidence).toBe("Medium");
    expect(rv.findings.map((f) => f.title)).toEqual(expect.arrayContaining(["Relies on one method", "Weights far from the AI suggestion"]));
    expect(rv.questions).toHaveLength(1);
  });
});

describe("gates", () => {
  it("walks gate 1 and gate 2 with the engine's rules", async () => {
    const id = await runSample();
    const good = { a: pct(SAMPLE.advice.a.weights), b: pct(SAMPLE.advice.b.weights) };
    expect((await signOff(id, { by: "R", regNo: "X", finalN: "1000", finalD: "1463", confirm: true })))
      .toEqual({ ok: false, problems: ["Approve the weights and assumptions first"] });
    let res = await approveWeights(id, { by: "R. Valuer", confirm: false, percents: good });
    expect(res.ok).toBe(false);
    res = await approveWeights(id, { by: "R. Valuer", confirm: true, percents: { ...good, b: { ...good.b, nav: "10" } } });
    expect(res).toEqual({ ok: false, problems: ["Beta Fabrics Ltd: weights add up to 110%; they must add up to 100%"] });
    expect(await approveWeights(id, { by: "R. Valuer", confirm: true, percents: good })).toEqual({ ok: true });
    expect(getRunSync(id)!.gate1!.changed).toBe(false);

    const signIn = { by: "R. Valuer", regNo: "IBBI/RV/00/0000/00000", finalN: "1000", finalD: "1463", confirm: true };
    res = await signOff(id, signIn);
    expect(res.ok).toBe(false);
    expect(rule83(getRunSync(id)!).covered).toBe(7);
    await saveDetails(id, {
      details: { appointingAuthority: "Boards", appointmentDate: "2026-11-20", otherExperts: "None", interestDisclosure: "No interest", inspections: "Management discussions" },
      descriptions: { a: "Spins yarn.", b: "Finishes fabric." },
    });
    expect(await signOff(id, signIn)).toEqual({ ok: true });
    const run = getRunSync(id)!;
    expect(rule83(run)).toMatchObject({ covered: 12, todo: 0 });
    expect(run.gate2).toMatchObject({ finalN: 1000, finalD: 1463 });
    expect((await approveWeights(id, { by: "X", confirm: true, percents: good })).ok).toBe(false);
  });
});

describe("words", () => {
  it("writes share counts the way schemes do", () => {
    expect(words(1000)).toBe("One Thousand");
    expect(words(1463)).toBe("One Thousand Four Hundred Sixty Three");
    expect(words(17_95_601)).toBe("Seventeen Lakh Ninety Five Thousand Six Hundred One");
  });
});
