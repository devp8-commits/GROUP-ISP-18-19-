import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { Severity } from "../lib/types";

const cx = (...c: (string | false | undefined)[]) => c.filter(Boolean).join(" ");

export function Card({ children, className, gate, id }: { children: ReactNode; className?: string; gate?: string; id?: string }) {
  return (
    <section id={id} className={cx("rounded-[10px] bg-white p-5", gate ? "border-2 border-blue-700" : "border border-zinc-300", className)}>
      {gate && <div className="mb-3 text-xs font-bold uppercase tracking-wider text-blue-700">◆ {gate}</div>}
      {children}
    </section>
  );
}

export function PageHead({ title, lead }: { title: ReactNode; lead?: ReactNode }) {
  return (
    <div>
      <h1 className="text-[28px] font-bold tracking-tight text-zinc-900">{title}</h1>
      {lead && <p className="mt-1.5 max-w-3xl text-zinc-500">{lead}</p>}
    </div>
  );
}

type BtnProps = { children: ReactNode; to?: string; onClick?: () => void; secondary?: boolean; type?: "button" | "submit"; disabled?: boolean };
export function Button({ children, to, onClick, secondary, type = "button", disabled }: BtnProps) {
  const cls = cx(
    "inline-flex items-center justify-center rounded-[7px] border px-[18px] py-[10px] text-[15px] transition-colors",
    secondary ? "border-zinc-900 bg-white font-medium text-zinc-900 hover:bg-zinc-50" : "border-zinc-900 bg-zinc-900 font-semibold text-white hover:bg-zinc-700",
    disabled && "cursor-not-allowed border-zinc-400 bg-zinc-400 text-white hover:bg-zinc-400",
  );
  if (to) return <Link className={cls} to={to}>{children}</Link>;
  return <button className={cls} type={type} onClick={onClick} disabled={disabled}>{children}</button>;
}

export function Actions({ children }: { children: ReactNode }) {
  return <div className="flex flex-wrap items-center justify-between gap-2.5">{children}</div>;
}

export type Tone = "ok" | "warn" | "bad" | "plain";
const pillTone: Record<Tone, string> = {
  ok: "border-green-700 bg-green-50 text-green-700",
  warn: "border-amber-700 bg-amber-50 text-amber-800",
  bad: "border-red-700 bg-red-50 text-red-700",
  plain: "border-zinc-400 bg-white text-zinc-700",
};
export function Pill({ tone = "plain", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={cx("inline-block whitespace-nowrap rounded-full border px-2.5 py-1 text-[12.5px] font-semibold", pillTone[tone])}>{children}</span>;
}

export function Stat({ big, label, tone }: { big: ReactNode; label: ReactNode; tone?: Tone }) {
  return (
    <div className="rounded-[10px] border border-zinc-300 px-[18px] py-4">
      <div className={cx("text-[26px] font-bold leading-tight", tone === "bad" && "text-red-700")}>{big}</div>
      <div className="text-[13px] text-zinc-500">{label}</div>
    </div>
  );
}

export function TableWrap({ children }: { children: ReactNode }) {
  return <div className="overflow-x-auto rounded-[10px] border border-zinc-300"><table className="w-full border-collapse text-sm">{children}</table></div>;
}
export const th = "bg-zinc-100 px-3.5 py-2.5 text-left font-semibold";
export const td = "border-t border-zinc-200 px-3.5 py-2.5 align-top";
export const num = "text-right whitespace-nowrap tabular-nums";

export function Problems({ problems }: { problems?: string[] }) {
  if (!problems?.length) return null;
  return (
    <div role="alert" className="rounded-[10px] border border-red-700 bg-red-50 px-[18px] py-3.5">
      <strong>Please fix these and try again:</strong>
      <ul className="mt-1 list-disc pl-5">{problems.map((p) => <li key={p} className="my-1">{p}</li>)}</ul>
    </div>
  );
}

export const severityTone: Record<Severity, string> = {
  pass: "text-green-700", minor: "text-amber-700", major: "text-red-700", fail: "text-red-700",
};
export const severityLabel: Record<Severity, string> = { pass: "Pass", minor: "Minor", major: "Major", fail: "Fail" };
export const verdictTone = (v: string): Tone => (v === "Fair" ? "ok" : v === "Not fair" ? "bad" : "warn");

/** Right-hand FinValue panel: short notes worked out from the inputs (no chat until the LLM layer exists). */
export function Panel({ title, badge = "RULE-BASED", notes, children }: { title: string; badge?: string; notes: { tone?: Tone; body: ReactNode }[]; children?: ReactNode }) {
  const edge: Record<Tone, string> = { ok: "border-l-[3px] border-l-green-700", warn: "border-l-[3px] border-l-amber-700", bad: "border-l-[3px] border-l-red-700", plain: "" };
  return (
    <div className="rounded-xl border border-zinc-300 bg-zinc-50 p-4">
      <div className="mb-3 flex items-center justify-between">
        <b className="text-[15px]">{title}</b>
        {badge && <small className="rounded border border-zinc-400 px-1.5 py-0.5 text-[10.5px] font-bold tracking-wider text-zinc-500">{badge}</small>}
      </div>
      <div className="flex flex-col gap-2.5">
        {notes.map((n, i) => (
          <div key={i} className={cx("rounded-lg border border-zinc-200 bg-white px-3.5 py-3 text-[13.5px]", edge[n.tone ?? "plain"])}>{n.body}</div>
        ))}
        {children}
      </div>
    </div>
  );
}

export const inputCls = "w-full rounded-md border border-zinc-400 bg-white px-2.5 py-2 text-[15px] disabled:bg-zinc-100 disabled:text-zinc-500";
export function Field({ id, label, children }: { id: string; label: ReactNode; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 mt-3 block text-sm font-medium">{label}</label>
      {children}
    </div>
  );
}
