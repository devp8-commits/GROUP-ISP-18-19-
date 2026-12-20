import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { Layout } from "../components/Layout";
import { Actions, Button, Card, PageHead, Panel } from "../components/ui";
import { LOOKUP_LABEL, attachFile, CASE_FILES, missingRequired, removeFile, useCase, type CaseFile, type FileSlot } from "../services/cases";
import { runSample } from "../services/finvalue";
import { useSession } from "../services/auth";

const ENGINE = "https://github.com/devp8-commits/GROUP-ISP-18-19-";

const GROUPS = [
  { key: "transferee", title: "Transferee company", sub: "Issues new shares" },
  { key: "transferor", title: "Transferor company", sub: "Merges in" },
  { key: "peers", title: "Peers", sub: "Listed comparable companies" },
] as const;

function size(n: number) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function FileSlotCard({ c, slot, label, hint, accept, required }: { c: CaseFile; slot: FileSlot; label: string; hint: string; accept: string; required: boolean }) {
  const f = c.files[slot];
  return (
    <div className={`rounded-[10px] border-[1.5px] border-dashed p-3.5 ${f ? "border-green-700 bg-green-50" : "border-zinc-400 bg-zinc-50"}`}>
      <div className="flex items-center justify-between gap-2">
        <div className="text-[11.5px] font-bold uppercase tracking-wider text-zinc-500">{label}</div>
        <span className={`text-[11.5px] font-semibold ${required ? "text-blue-700" : "text-zinc-500"}`}>{required ? "Required" : "Optional"}</span>
      </div>
      <div className="mt-1.5 text-[13px] text-zinc-600">{hint}</div>
      {f ? (
        <div className="mt-2.5 flex items-center justify-between gap-2 rounded-md border border-green-700 bg-white px-2.5 py-2 text-sm">
          <div className="min-w-0">
            <div className="truncate font-medium text-green-700" title={f.name}>✓ {f.name}</div>
            <div className="text-[12px] text-zinc-500">{size(f.size)} · added {f.at}</div>
          </div>
          <button type="button" className="flex-none rounded border border-zinc-400 px-2 py-1 text-[12.5px] hover:border-zinc-900" onClick={() => removeFile(c.id, slot)}>
            Remove
          </button>
        </div>
      ) : (
        <input
          type="file"
          accept={accept}
          aria-label={`${label}, ${hint}`}
          className="mt-2.5 w-full rounded-md border border-zinc-300 bg-white p-1.5 text-sm file:mr-3 file:rounded file:border-0 file:bg-zinc-900 file:px-2.5 file:py-1 file:text-white"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) attachFile(c.id, slot, { name: file.name, size: file.size, type: file.type });
            e.target.value = "";
          }}
        />
      )}
    </div>
  );
}

export default function CaseFilePage() {
  const { caseId } = useParams();
  const c = useCase(caseId);
  const session = useSession();
  const nav = useNavigate();

  if (!session) return <Navigate to="/" replace />;
  if (!c) {
    return (
      <Layout current="upload">
        <PageHead title="Case not found" lead="There is no case file with this id in this browser." />
        <div><Button to="/cases">Find a case</Button></div>
      </Layout>
    );
  }

  const label = `${LOOKUP_LABEL[c.type]} ${c.number}`;
  const missing = missingRequired(c);
  const attached = Object.keys(c.files).length;
  const start = async () => nav(`/run/${await runSample(c.id)}/checks`);

  return (
    <Layout
      current="upload"
      caseRef={{ id: c.id, label: `Case file · ${label}` }}
      aside={
        <Panel
          title="What to upload"
          badge="GUIDE"
          notes={[
            { body: <><b>One workbook per company</b> from the template: company details, financials, profit history, cash flow forecast (optional) and, for the weight suggestions, listing status, years of history and assets.</> },
            { body: <><b>Share price CSV</b> straight from NSE or BSE. FinValue works out the 90- and 10-day VWAP and the frequent-trading test. Skip it for an unlisted company.</> },
            { body: <><b>Peers CSV</b> with each listed peer's EV/EBITDA. With fewer than 3 peers the comparable-companies method gets no weight.</> },
            { tone: "ok", body: "FinValue never fills in a missing value. Every gap is listed so you can fix the file." },
          ]}
        />
      }
    >
      <PageHead
        title={`Case file · ${label}`}
        lead="Upload everything for this valuation here. Once the required files are in, run the valuation; it then moves through checks, weights, ratio and sign-off as before."
      />

      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
        Files are recorded against this case, but their contents are not read yet. Valuations still use the sample numbers until the FinValue engine is connected: run <code className="rounded bg-white px-1">python app.py</code> from{" "}
        <a className="text-blue-700 underline" href={ENGINE}>GROUP-ISP-18-19-</a>.
      </div>

      <Card>
        <div className="grid gap-5 md:grid-cols-3">
          {GROUPS.map((g) => (
            <div key={g.key} className="flex flex-col gap-3">
              <div>
                <h2 className="text-lg font-bold">{g.title}</h2>
                <p className="text-[13px] text-zinc-500">{g.sub}</p>
              </div>
              {CASE_FILES.filter((f) => f.group === g.key).map((f) => (
                <FileSlotCard key={f.slot} c={c} slot={f.slot} label={f.label} hint={f.hint} accept={f.accept} required={f.required} />
              ))}
            </div>
          ))}
        </div>
        <p className="mt-4 text-[13px] text-zinc-500">Rates as 12% · amounts in INR crore · dates YYYY-MM-DD · {attached} of {CASE_FILES.length} files attached</p>
        <div className="mt-5">
          <Actions>
            <div className="text-[13px] text-zinc-600">
              {missing.length ? <>Still needed: {missing.join(", ")}</> : <span className="font-semibold text-green-700">All required files are in.</span>}
            </div>
            <Button onClick={start} disabled={missing.length > 0}>Run valuation →</Button>
          </Actions>
        </div>
      </Card>

      <Card className="bg-white">
        <Actions>
          <div>
            <h2 className="text-lg font-bold">Try it with the sample files</h2>
            <p className="text-[13px] text-zinc-500">Two made-up textile companies: Alpha Textiles Ltd issues shares to Beta Fabrics Ltd's shareholders. Skips the uploads.</p>
          </div>
          <Button secondary onClick={start}>Run with the sample files</Button>
        </Actions>
      </Card>

      <div className="text-[13px] text-zinc-500">
        Wrong case? <Link className="text-blue-700 underline" to="/cases">Find another case</Link>.
      </div>
    </Layout>
  );
}
