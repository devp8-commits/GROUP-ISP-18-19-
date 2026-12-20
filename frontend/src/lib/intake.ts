// Pure checks for the sign-in, KYC and case lookup screens. No storage here, so they are easy to test.

export const ROLES = ["Registered Valuer", "Company representative", "Reviewer"] as const;
export type Role = (typeof ROLES)[number];

export interface Kyc {
  fullName: string;
  pan: string;
  role: Role;
  ibbiRegNo: string;
}

export const LOOKUP_TYPES = [
  ["case", "Case no."],
  ["account", "Account no."],
  ["registration", "Registration no."],
] as const;
export type LookupType = (typeof LOOKUP_TYPES)[number][0];

export const LOOKUP_HINTS: Record<LookupType, string> = {
  case: "e.g. FV-2026-0412 (letters, digits, - or /)",
  account: "e.g. 0012345678 (6–20 letters or digits)",
  registration: "e.g. CIN L17120MH2010PLC123456 (6–30 letters, digits, - or /)",
};

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const PAN = /^[A-Z]{5}[0-9]{4}[A-Z]$/;

export function checkSignIn(email: string, password: string): string[] {
  const problems: string[] = [];
  if (!EMAIL.test(email.trim())) problems.push("Enter a valid email address");
  if (password.length < 8) problems.push("Password must be at least 8 characters");
  return problems;
}

export function checkKyc(k: Kyc, consent: boolean): string[] {
  const problems: string[] = [];
  if (!k.fullName.trim()) problems.push("Enter your full name as it appears on your PAN card");
  if (!PAN.test(k.pan.trim().toUpperCase())) problems.push("PAN must be 10 characters: 5 letters, 4 digits, 1 letter");
  if (k.role === "Registered Valuer" && !k.ibbiRegNo.trim()) problems.push("Enter your IBBI registration number");
  if (!consent) problems.push("Tick the box to confirm your details and agree to KYC checks");
  return problems;
}

const PATTERNS: Record<LookupType, RegExp> = {
  case: /^[A-Za-z0-9][A-Za-z0-9/_-]{3,29}$/,
  account: /^[A-Za-z0-9-]{6,20}$/,
  registration: /^[A-Za-z0-9/-]{6,30}$/,
};

export function normaliseLookup(raw: string): string {
  return raw.trim().toUpperCase();
}

export function checkLookup(type: LookupType, raw: string): string[] {
  const value = normaliseLookup(raw);
  if (!value) return [`Enter the ${LOOKUP_TYPES.find(([t]) => t === type)![1].toLowerCase()}`];
  if (!PATTERNS[type].test(value)) return [`That ${LOOKUP_TYPES.find(([t]) => t === type)![1].toLowerCase()} doesn't look right. ${LOOKUP_HINTS[type]}`];
  return [];
}
