// Case files: one per case, account or registration number. Each holds the files attached to it.
// Only file details (name, size, type) are kept here; the contents are not read until the engine is
// connected. Like the runs, cases live in this browser's localStorage.
import { useSyncExternalStore } from "react";
import type { LookupType } from "../lib/intake";
import { normaliseLookup } from "../lib/intake";

const KEY = "finvalue.cases.v1";

/** The files a valuation needs. `required` ones must be attached before the valuation can run. */
export const CASE_FILES = [
  { slot: "transferee-wb", group: "transferee", title: "Transferee workbook", label: "Company workbook (.xlsx)", hint: "Transferee company · filled from the FinValue template", accept: ".xlsx", required: true },
  { slot: "transferee-px", group: "transferee", title: "Transferee prices", label: "Share price history (.csv)", hint: "Transferee · NSE/BSE download · not needed if unlisted", accept: ".csv", required: false },
  { slot: "transferor-wb", group: "transferor", title: "Transferor workbook", label: "Company workbook (.xlsx)", hint: "Transferor company · filled from the FinValue template", accept: ".xlsx", required: true },
  { slot: "transferor-px", group: "transferor", title: "Transferor prices", label: "Share price history (.csv)", hint: "Transferor · NSE/BSE download · not needed if unlisted", accept: ".csv", required: false },
  { slot: "peers", group: "peers", title: "Peer multiples", label: "Peer multiples (.csv)", hint: "Columns: peer, ev_ebitda", accept: ".csv", required: true },
] as const;
export type FileSlot = (typeof CASE_FILES)[number]["slot"];

export interface AttachedFile {
  name: string;
  size: number;
  type: string;
  at: string;
}

export interface CaseFile {
  id: string;
  type: LookupType;
  number: string;
  createdAt: string;
  files: Partial<Record<FileSlot, AttachedFile>>;
}

type Store = Record<string, CaseFile>;
type Listener = () => void;
const listeners = new Set<Listener>();

function read(): Store {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}
let memory: Store = read();

function write(next: Store) {
  try {
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    /* storage unavailable: cases last for this visit only */
  }
  memory = next;
  listeners.forEach((l) => l());
}

function subscribe(l: Listener) {
  listeners.add(l);
  return () => listeners.delete(l);
}

const stamp = () => {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
};

export function useCase(id: string | undefined): CaseFile | undefined {
  return useSyncExternalStore(subscribe, () => (id ? memory[id] : undefined));
}

/** Opens the case file with this number, or creates it in this browser if it is new. */
export function openCase(type: LookupType, raw: string): { id: string; created: boolean } {
  const number = normaliseLookup(raw);
  const existing = Object.values(memory).find((c) => c.type === type && c.number === number);
  if (existing) return { id: existing.id, created: false };
  const id = Math.random().toString(16).slice(2, 14).padEnd(12, "0");
  write({ ...memory, [id]: { id, type, number, createdAt: stamp(), files: {} } });
  return { id, created: true };
}

/** Creates a brand-new case file with a fresh case number (FV-YEAR-NNNN) and returns its id. */
export function createCase(): { id: string; number: string } {
  const year = new Date().getFullYear();
  let number = "";
  do {
    number = `FV-${year}-${String(Math.floor(1000 + Math.random() * 9000))}`;
  } while (Object.values(memory).some((c) => c.type === "case" && c.number === number));
  const id = Math.random().toString(16).slice(2, 14).padEnd(12, "0");
  write({ ...memory, [id]: { id, type: "case", number, createdAt: stamp(), files: {} } });
  return { id, number };
}

export function attachFile(id: string, slot: FileSlot, file: { name: string; size: number; type: string }) {
  const c = memory[id];
  if (!c) throw new Error("Unknown case");
  write({ ...memory, [id]: { ...c, files: { ...c.files, [slot]: { ...file, at: stamp() } } } });
}

export function removeFile(id: string, slot: FileSlot) {
  const c = memory[id];
  if (!c) return;
  const files = { ...c.files };
  delete files[slot];
  write({ ...memory, [id]: { ...c, files } });
}

/** Titles of the required files not yet attached, e.g. "Transferor workbook". */
export function missingRequired(c: CaseFile): string[] {
  return CASE_FILES.filter((f) => f.required && !c.files[f.slot]).map((f) => f.title);
}

export const LOOKUP_LABEL: Record<LookupType, string> = { case: "Case no.", account: "Account no.", registration: "Registration no." };
