export type Method = "market" | "ccm" | "dcf" | "ecv" | "nav";
export type Slot = "a" | "b";
/** Weights as fractions of 1 (0.3 = 30%). */
export type Weights = Record<Method, number>;
export type Values = Record<Method, number | null>;
export type Severity = "pass" | "minor" | "major" | "fail";
export type Confidence = "High" | "Medium" | "Low";

export interface Company {
  slot: Slot;
  name: string;
  short: string;
  role: string;
  faceValue: number;
  sharesCrore: number;
  valuationDate: string;
  currency: string;
  wacc: number;
  terminalGrowth: number;
  forecastYears: number;
  description: string;
  marketNotes: string[];
  values: Values;
  workings: Record<Method, string>;
}

export interface Advice {
  weights: Weights;
  reasons: Record<Method, string>;
  confidence: Confidence;
  wouldChange: string[];
}

export interface Finding {
  severity: Severity;
  title: string;
  detail: string;
}

export interface Sample {
  companies: Record<Slot, Company>;
  peers: number;
  sources: { file: string; what: string }[];
  advice: Record<Slot, Advice>;
  scenarios: Record<string, Weights>;
  /** Engine findings that do not depend on the weights (e.g. consistency, P/E comparison). */
  engineReview: { verdict: string; confidence: Confidence; findings: Finding[]; questions: string[] };
}

export interface Gate1 { by: string; at: string; changed: boolean }
export interface Gate2 { by: string; regNo: string; at: string; finalN: number; finalD: number }

export const DETAIL_FIELDS = [
  ["valuerName", "Registered Valuer name"],
  ["valuerRegNo", "IBBI registration no."],
  ["appointingAuthority", "Appointing authority"],
  ["appointmentDate", "Date of appointment"],
  ["otherExperts", "Other experts relied on"],
  ["interestDisclosure", "Disclosure of interest or conflict"],
  ["inspections", "Inspections and investigations"],
] as const;
export type DetailKey = (typeof DETAIL_FIELDS)[number][0];

export interface Run {
  id: string;
  createdAt: string;
  weights: Record<Slot, Weights>;
  details: Partial<Record<DetailKey, string>>;
  descriptions: Record<Slot, string>;
  gate1?: Gate1;
  gate2?: Gate2;
  /** The case file this valuation was run from. */
  caseId?: string;
  /** Human corrections to the company inputs, made on the Checks and values screen. */
  patches?: Partial<Record<Slot, CompanyPatch>>;
  corrections?: CorrectionEntry[];
}

/** Fields a person can correct. Values are per share; a value of null means "no value". */
export interface CompanyPatch {
  valuationDate?: string;
  currency?: string;
  wacc?: number;
  terminalGrowth?: number;
  forecastYears?: number;
  values?: Partial<Values>;
}

export interface CorrectionEntry {
  at: string;
  by: string;
  reason: string;
  changes: string[];
}
