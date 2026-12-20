import { describe, expect, it } from "vitest";
import { checkKyc, checkLookup, checkSignIn } from "../lib/intake";

describe("sign-in", () => {
  it("needs a valid email and an 8+ character password", () => {
    expect(checkSignIn("name@firm.com", "longenough")).toEqual([]);
    expect(checkSignIn("not-an-email", "longenough")).toHaveLength(1);
    expect(checkSignIn("name@firm.com", "short")).toHaveLength(1);
  });
});

describe("KYC", () => {
  const ok = { fullName: "Asha Rao", pan: "ABCDE1234F", role: "Registered Valuer" as const, ibbiRegNo: "IBBI/RV/01/2020" };
  it("passes with a full PAN, name and consent", () => {
    expect(checkKyc(ok, true)).toEqual([]);
  });
  it("rejects a malformed PAN, a missing IBBI number for a valuer, and no consent", () => {
    expect(checkKyc({ ...ok, pan: "ABC123" }, true)).toHaveLength(1);
    expect(checkKyc({ ...ok, ibbiRegNo: "" }, true)).toHaveLength(1);
    expect(checkKyc(ok, false)).toHaveLength(1);
  });
  it("does not need an IBBI number for a company representative", () => {
    expect(checkKyc({ ...ok, role: "Company representative", ibbiRegNo: "" }, true)).toEqual([]);
  });
});

describe("case lookup", () => {
  it("accepts a case, account or registration number in its format", () => {
    expect(checkLookup("case", "fv-2026-0412")).toEqual([]);
    expect(checkLookup("account", "0012345678")).toEqual([]);
    expect(checkLookup("registration", "L17120MH2010PLC123456")).toEqual([]);
  });
  it("reports an empty or malformed number", () => {
    expect(checkLookup("case", "  ")).toHaveLength(1);
    expect(checkLookup("account", "12 34")).toHaveLength(1);
  });
});
