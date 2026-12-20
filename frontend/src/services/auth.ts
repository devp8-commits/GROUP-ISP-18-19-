import { useSyncExternalStore } from "react";
import { checkKyc, type Kyc } from "../lib/intake";
import { readSupabaseSession, startGoogleOAuth, finishGoogleOAuth, clearSupabaseSession } from "./supabase";

const KEY = "finvalue.session.v2";
export interface Session { email: string; kyc: Kyc; at: string; }
type Listener = () => void;
const listeners = new Set<Listener>();
function readKyc(): Session | null {
  try { return JSON.parse(localStorage.getItem(KEY) || "null") as Session | null; }
  catch { return null; }
}
let memory: Session | null = readKyc();
function publish(next: Session | null) {
  memory = next;
  if (next) localStorage.setItem(KEY, JSON.stringify(next));
  else localStorage.removeItem(KEY);
  listeners.forEach((listener) => listener());
}
function subscribe(listener: Listener) { listeners.add(listener); return () => listeners.delete(listener); }
export function useSession(): Session | null { return useSyncExternalStore(subscribe, () => memory); }

export function signInWithGoogle() { startGoogleOAuth(); }

/** Consume Supabase's browser OAuth callback and establish the local app session. */
export async function completeGoogleSignIn(): Promise<string | null> {
  const result = await finishGoogleOAuth();
  if (!result) return null;
  const existing = readKyc();
  publish({
    email: result.email,
    kyc: existing?.kyc ?? { fullName: "", pan: "", role: "Registered Valuer", ibbiRegNo: "" },
    at: new Date().toISOString(),
  });
  return result.email;
}

export function saveKyc(input: { kyc: Kyc; consent: boolean }): string[] {
  const problems = checkKyc(input.kyc, input.consent);
  if (problems.length) return problems;
  const current = memory;
  if (!current) return ["Sign in with Google before continuing."];
  publish({ ...current, kyc: { ...input.kyc, fullName: input.kyc.fullName.trim(), pan: input.kyc.pan.trim().toUpperCase(), ibbiRegNo: input.kyc.ibbiRegNo.trim() } });
  return [];
}

export async function signOut() {
  await clearSupabaseSession();
  publish(null);
}
export function hasSupabaseAccessToken() { return !!readSupabaseSession()?.access_token; }
