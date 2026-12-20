import type { ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { SAMPLE } from "../data/sample";
import { checksPassed } from "../lib/companies";
import type { Run } from "../lib/types";
import { signOut, useSession } from "../services/auth";

export const STEPS = [
  ["auth", "1 Sign in & KYC"],
  ["case", "2 Find case"],
  ["upload", "3 Case file"],
  ["checks", "4 Checks & values"],
  ["weights", "5 Approve weights ◆"],
  ["ratio", "6 Ratio & fairness"],
  ["signoff", "7 Details & sign-off ◆"],
  ["report", "8 Report"],
] as const;
export type Step = (typeof STEPS)[number][0];

export interface CaseRef {
  id: string;
  label: string;
}

/**
 * App frame. On a laptop (lg and up) the steps sit in a left sidebar, like a Mac app; on a phone they
 * wrap into pills under the header. The header stays at the top of the window.
 */
export function Layout({ current, run, caseRef, aside, children }: { current: Step; run?: Run; caseRef?: CaseRef; aside?: ReactNode; children: ReactNode }) {
  const nav = useNavigate();
  const session = useSession();
  const order = STEPS.map(([s]) => s);
  const cur = order.indexOf(current);
  const g1 = !!run?.gate1, g2 = !!run?.gate2;
  const caseId = caseRef?.id ?? run?.caseId;
  const done: Record<Step, boolean> = {
    auth: !!session && cur > 0,
    case: !!caseId && cur > 1,
    upload: !!run && cur > 2,
    checks: !!run && cur > 3,
    weights: g1,
    ratio: (g1 && cur > 5) || g2,
    signoff: g2,
    report: false,
  };
  // A failed check holds back every step after Checks and values until a person corrects the data.
  const held = !!run && !checksPassed(run);
  const reachable: Record<Step, boolean> = {
    auth: true,
    case: !!session,
    upload: !!session && !!caseId,
    checks: !!run,
    weights: !!run && !held,
    ratio: !!run && g1,
    signoff: !!run && g1,
    report: !!run && !held,
  };
  const target = (slug: Step): string | null => {
    if (slug === "auth") return "/";
    if (slug === "case") return "/cases";
    if (slug === "upload") return caseId ? `/case/${caseId}` : null;
    return run ? `/run/${run.id}/${slug}` : null;
  };
  const a = SAMPLE.companies.a, b = SAMPLE.companies.b;
  const subtitle = run
    ? `${b.name} → ${a.name} · valuation date ${a.valuationDate}`
    : caseRef
      ? caseRef.label
      : session
        ? "Choose a case to start"
        : "Sign in to start";

  return (
    <div className="min-h-screen bg-zinc-50 text-[15px] leading-[1.45] text-zinc-900">
      <header className="sticky top-0 z-10 flex h-14 items-center justify-between gap-3 border-b border-zinc-300 bg-white px-4 print:hidden lg:px-6">
        <div className="flex min-w-0 items-center gap-3">
          <Link to="/" aria-label="FinValue home" className="grid size-8 flex-none place-items-center rounded-lg bg-zinc-900 text-xs font-extrabold text-white no-underline">FV</Link>
          <div className="truncate text-[16px] font-bold">FinValue</div>
          <div className="hidden min-w-0 border-l border-zinc-300 pl-3 sm:block">
            <div className="truncate text-[13px] font-semibold">Share exchange ratio</div>
            <div className="truncate text-[12px] text-zinc-500">{subtitle}</div>
          </div>
        </div>
        <div className="flex flex-none items-center gap-2">
          {g2 ? (
            <div className="hidden rounded-md border border-green-700 bg-green-50 px-2.5 py-1 text-xs text-green-700 md:block">✓ Signed off · locked</div>
          ) : (
            <div className="hidden rounded-md border border-dashed border-zinc-500 px-2.5 py-1 text-xs text-zinc-700 md:block">Draft · the Registered Valuer decides</div>
          )}
          {session && (
            <>
              <div className="hidden max-w-[200px] truncate text-[13px] text-zinc-600 lg:block" title={session.email}>{session.kyc.fullName}</div>
              <button
                type="button"
                className="rounded-md border border-zinc-400 bg-white px-2.5 py-1 text-[13px] hover:border-zinc-900"
                onClick={() => { signOut(); nav("/"); }}
              >
                Sign out
              </button>
            </>
          )}
        </div>
      </header>

      <div className="lg:flex">
        <nav
          aria-label="Steps"
          className="flex flex-wrap gap-2 border-b border-zinc-300 bg-zinc-100 px-4 py-3 text-[13px] print:hidden lg:sticky lg:top-14 lg:h-[calc(100vh-3.5rem)] lg:w-60 lg:flex-none lg:flex-col lg:gap-1 lg:overflow-y-auto lg:border-b-0 lg:border-r lg:bg-white lg:px-3 lg:py-4"
        >
          {STEPS.map(([slug, label]) => {
            const isCur = slug === current;
            const link = target(slug);
            const cls = isCur
              ? "border-zinc-900 bg-zinc-900 font-semibold text-white"
              : done[slug] ? "border-green-700 bg-white text-green-700"
              : reachable[slug] ? "border-zinc-400 bg-white text-zinc-700 hover:border-zinc-900"
              : "border-zinc-400 bg-transparent text-zinc-700 opacity-45";
            const text = `${done[slug] && !isCur ? "✓ " : ""}${label}`;
            const base = `rounded-full border px-3 py-1.5 no-underline lg:rounded-lg lg:py-2 ${cls}`;
            if (isCur || !reachable[slug] || !link) {
              return <span key={slug} className={base} aria-current={isCur ? "step" : undefined} title={!reachable[slug] ? (held ? "Fix the failed checks on Checks and values first" : "Finish the earlier steps first") : undefined}>{text}</span>;
            }
            return <Link key={slug} className={base} to={link}>{text}</Link>;
          })}
        </nav>

        <div className="min-w-0 flex-1">
          <div className={`mx-auto grid max-w-[1200px] items-start gap-6 px-4 pb-12 pt-6 print:block print:p-0 lg:px-8 lg:pt-7 ${aside ? "xl:grid-cols-[minmax(0,1fr)_300px]" : ""}`}>
            <main className="flex min-w-0 flex-col gap-5">{children}</main>
            {aside && <aside className="flex flex-col gap-3.5 xl:sticky xl:top-20 print:hidden">{aside}</aside>}
          </div>
        </div>
      </div>
    </div>
  );
}
