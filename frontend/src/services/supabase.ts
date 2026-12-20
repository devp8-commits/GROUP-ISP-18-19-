const SUPABASE_URL = import.meta.env.VITE_SUPABASE_URL?.replace(/\/$/, "");
const SUPABASE_KEY = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
function config() {
  if (!SUPABASE_URL || !SUPABASE_KEY) throw new Error("Supabase is not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY.");
  return { url: SUPABASE_URL, key: SUPABASE_KEY };
}
export interface SupabaseAuthSession {
  access_token: string; refresh_token: string; expires_at?: number;
  user: { id: string; email?: string };
}
const SESSION_KEY = "finvalue.supabase.session.v1";
export function readSupabaseSession(): SupabaseAuthSession | null {
  try { const value = JSON.parse(localStorage.getItem(SESSION_KEY) || "null") as SupabaseAuthSession | null; return value?.access_token ? value : null; }
  catch { return null; }
}
function saveSupabaseSession(session: SupabaseAuthSession | null) {
  if (session) localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  else localStorage.removeItem(SESSION_KEY);
}
export function startGoogleOAuth() {
  const { url } = config();
  const redirectTo = window.location.origin + "/";
  window.location.assign(`${url}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(redirectTo)}`);
}
export async function finishGoogleOAuth(): Promise<{email: string} | null> {
  const hash = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const accessToken = hash.get("access_token");
  const refreshToken = hash.get("refresh_token");
  const errorDescription = hash.get("error_description") || hash.get("error");
  if (errorDescription) {
    window.history.replaceState({}, document.title, window.location.pathname + window.location.search);
    throw new Error(errorDescription.replace(/\+/g, " "));
  }
  if (!accessToken || !refreshToken) return null;
  const { url, key } = config();
  const response = await fetch(`${url}/auth/v1/user`, { headers: { apikey: key, Authorization: `Bearer ${accessToken}` } });
  const user = await response.json().catch(() => ({}));
  if (!response.ok || !user.id) throw new Error(user.message || "Google sign-in succeeded but Supabase could not load the user.");
  const session: SupabaseAuthSession = {
    access_token: accessToken, refresh_token: refreshToken,
    expires_at: Number(hash.get("expires_at") || 0) || undefined,
    user: { id: user.id, email: user.email },
  };
  saveSupabaseSession(session);
  window.history.replaceState({}, document.title, window.location.pathname + window.location.search);
  return { email: user.email || "" };
}
export async function clearSupabaseSession() {
  const session = readSupabaseSession();
  if (session) {
    const { url, key } = config();
    await fetch(`${url}/auth/v1/logout`, { method: "POST", headers: { apikey: key, Authorization: `Bearer ${session.access_token}` } }).catch(() => undefined);
  }
  saveSupabaseSession(null);
}
export async function invokeValuationFunction<T>(body: unknown): Promise<T> {
  const { url, key } = config();
  const session = readSupabaseSession();
  if (!session?.access_token) throw new Error("Please sign in with Google before running a valuation.");
  const response = await fetch(`${url}/functions/v1/swap-ratio-valuation`, {
    method: "POST",
    headers: { "Content-Type": "application/json", apikey: key, Authorization: `Bearer ${session.access_token}` },
    body: JSON.stringify(body),
  });
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || result.message || `Valuation function failed (HTTP ${response.status}).`);
  return result as T;
}
