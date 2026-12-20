import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Layout } from "../components/Layout";
import { Actions, Button, Card, Field, PageHead, Panel, Problems, inputCls } from "../components/ui";
import { ROLES, type Role } from "../lib/intake";
import { completeGoogleSignIn, saveKyc, signInWithGoogle, useSession } from "../services/auth";
import { createCase } from "../services/cases";

export default function SignIn({ newCase = false }: { newCase?: boolean }) {
  const nav = useNavigate();
  const session = useSession();
  const [fullName, setFullName] = useState(session?.kyc.fullName ?? "");
  const [pan, setPan] = useState(session?.kyc.pan ?? "");
  const [role, setRole] = useState<Role>(session?.kyc.role ?? "Registered Valuer");
  const [ibbiRegNo, setIbbiRegNo] = useState(session?.kyc.ibbiRegNo ?? "");
  const [consent, setConsent] = useState(false);
  const [problems, setProblems] = useState<string[]>();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    completeGoogleSignIn().then(() => {
      if (active) setProblems(undefined);
    }).catch((error: unknown) => {
      if (active) setProblems([(error as Error).message || "Google sign-in failed."]);
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (session) {
      setFullName(session.kyc.fullName);
      setPan(session.kyc.pan);
      setRole(session.kyc.role);
      setIbbiRegNo(session.kyc.ibbiRegNo);
    }
  }, [session]);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const validation = saveKyc({ kyc: { fullName, pan, role, ibbiRegNo }, consent });
    if (validation.length) { setProblems(validation); return; }
    setProblems(undefined);
    if (newCase) {
      const { id } = createCase();
      nav(`/case/${id}`, { replace: true });
    } else {
      nav("/cases");
    }
  };

  return (
    <Layout
      current="auth"
      aside={<Panel title="Before you start" badge="GUIDE" notes={[
        { body: <><b>Google sign-in</b> securely authenticates your FinValue account through Supabase Auth.</> },
        { body: <><b>KYC</b> is completed after Google sign-in. Enter your name, PAN and applicable IBBI registration number.</> },
        { tone: "warn", body: <><b>Prototype KYC.</b> These KYC details are currently stored in this browser and are not independently verified.</> },
      ]} />}
    >
      <PageHead title="Sign in and verify" lead="Sign in securely with your Google account, then complete the KYC details required to start a valuation." />
      {!session ? (
        <Card>
          <h2 className="text-lg font-bold">Continue with Google</h2>
          <p className="mb-5 text-[13px] text-zinc-500">Use your Google account to access FinValue. No separate FinValue password is required.</p>
          <button type="button" onClick={() => { setLoading(true); setProblems(undefined); try { signInWithGoogle(); } catch (error) { setLoading(false); setProblems([(error as Error).message]); } }} disabled={loading} className="flex w-full items-center justify-center gap-3 rounded-lg border border-zinc-300 bg-white px-4 py-3 font-semibold text-zinc-800 shadow-sm hover:bg-zinc-50 disabled:opacity-60">
            <svg aria-hidden="true" viewBox="0 0 48 48" className="size-5"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5Z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.76 7.18l7.73 6C44.42 37.98 46.98 31.84 46.98 24.55Z"/><path fill="#FBBC05" d="M10.53 28.59a14.4 14.4 0 0 1-.78-4.59c0-1.6.28-3.14.78-4.59l-7.98-6.19A23.9 23.9 0 0 0 0 24c0 3.87.93 7.53 2.56 10.78l7.97-6.19Z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.91-5.8l-7.73-6c-2.14 1.44-4.89 2.3-8.18 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 43.62 14.62 48 24 48Z"/></svg>
            Continue with Google
          </button>
          <p className="mt-4 text-xs text-zinc-500">You will be redirected to Google to approve sign-in.</p>
        </Card>
      ) : (
        <form onSubmit={submit} noValidate className="flex flex-col gap-5">
          <Card>
            <h2 className="text-lg font-bold">Google account connected</h2>
            <p className="text-[13px] text-zinc-500">Signed in as <strong>{session.email}</strong>. Complete KYC to continue.</p>
          </Card>
          <Card>
            <h2 className="text-lg font-bold">KYC details</h2>
            <p className="text-[13px] text-zinc-500">Enter your name and PAN exactly as shown on your PAN card.</p>
            <div className="grid gap-x-5 md:grid-cols-2">
              <Field id="fullName" label="Full name (as on PAN)">
                <input id="fullName" autoComplete="name" className={inputCls} value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </Field>
              <Field id="pan" label="PAN">
                <input id="pan" className={`${inputCls} uppercase`} maxLength={10} value={pan} onChange={(e) => setPan(e.target.value.toUpperCase())} placeholder="ABCDE1234F" />
              </Field>
              <Field id="role" label="You are a">
                <select id="role" className={inputCls} value={role} onChange={(e) => setRole(e.target.value as Role)}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select>
              </Field>
              <Field id="ibbi" label={<>IBBI registration no. {role === "Registered Valuer" ? "" : <span className="font-normal text-zinc-500">(optional)</span>}</>}>
                <input id="ibbi" className={inputCls} value={ibbiRegNo} onChange={(e) => setIbbiRegNo(e.target.value)} />
              </Field>
            </div>
            <label className="mt-4 flex items-start gap-2.5 text-[14px]">
              <input type="checkbox" className="mt-1" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>I confirm these details are mine and agree to FinValue's KYC checks.</span>
            </label>
          </Card>
          <Problems problems={problems} />
          <Actions><span className="text-[13px] text-zinc-500">Step 1 of 8</span><Button type="submit">Save KYC and continue →</Button></Actions>
        </form>
      )}
      {!session && <Problems problems={problems} />}
    </Layout>
  );
}
