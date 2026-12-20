import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Layout } from "../components/Layout";
import { Actions, Button, Card, PageHead, Panel, Problems, inputCls } from "../components/ui";
import { LOOKUP_HINTS, LOOKUP_TYPES, checkLookup, type LookupType } from "../lib/intake";
import { openCase } from "../services/cases";

export default function FindCase() {
  const nav = useNavigate();
  const [type, setType] = useState<LookupType>("case");
  const [value, setValue] = useState("");
  const [problems, setProblems] = useState<string[]>();

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const found = checkLookup(type, value);
    if (found.length) {
      setProblems(found);
      return;
    }
    const { id } = openCase(type, value);
    setProblems(undefined);
    nav(`/case/${id}`);
  };

  // A new case starts at sign-in and KYC; the case file is created once KYC is done.
  const createNew = () => {
    setProblems(undefined);
    nav("/", { state: { newCase: true } });
  };

  return (
    <Layout
      current="case"
      aside={
        <Panel
          title="Find the case"
          badge="GUIDE"
          notes={[
            { body: <><b>Case no.</b> is the reference your firm gives the valuation.</> },
            { body: <><b>Account no.</b> is the client account the valuation belongs to.</> },
            { body: <><b>Registration no.</b> is the company's registration, such as its CIN.</> },
            { tone: "ok", body: "If the number is new, a case file is opened for it in this browser." },
            { body: <><b>No number yet?</b> Create new case gives the valuation a fresh case no. (FV-year-NNNN).</> },
          ]}
        />
      }
    >
      <PageHead title="Find the case file" lead="Enter the case, account or registration number. You will then go to that case file, where the company files are uploaded." />
      <form onSubmit={submit} noValidate className="flex flex-col gap-5">
        <Card>
          <div role="radiogroup" aria-label="Number type" className="inline-flex flex-wrap gap-2">
            {LOOKUP_TYPES.map(([t, label]) => (
              <label
                key={t}
                className={`cursor-pointer rounded-full border px-3.5 py-1.5 text-[14px] ${type === t ? "border-zinc-900 bg-zinc-900 font-semibold text-white" : "border-zinc-400 bg-white text-zinc-700 hover:border-zinc-900"}`}
              >
                <input type="radio" className="sr-only" name="lookup-type" value={t} checked={type === t} onChange={() => { setType(t); setProblems(undefined); }} />
                {label}
              </label>
            ))}
          </div>
          <div className="mt-5">
            <label htmlFor="lookup" className="mb-1.5 block text-sm font-medium">{LOOKUP_TYPES.find(([t]) => t === type)![1]}</label>
            <input
              id="lookup"
              className={inputCls}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder={LOOKUP_HINTS[type]}
              autoComplete="off"
              autoFocus
            />
            <p className="mt-2 text-[13px] text-zinc-500">{LOOKUP_HINTS[type]}</p>
          </div>
        </Card>
        <Problems problems={problems} />
        <Actions>
          <Button secondary to="/">← Back to sign in</Button>
          <div className="flex flex-wrap gap-2.5">
            <Button secondary onClick={createNew}>+ Create new case</Button>
            <Button type="submit">Open case file →</Button>
          </div>
        </Actions>
      </form>
    </Layout>
  );
}
