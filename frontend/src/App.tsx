import type { ReactNode } from "react";
import { Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Button, PageHead } from "./components/ui";
import type { Run } from "./lib/types";
import { checksPassed } from "./lib/companies";
import { useSession } from "./services/auth";
import { useRun } from "./state/useRun";
import CaseFile from "./pages/CaseFile";
import Checks from "./pages/Checks";
import FindCase from "./pages/FindCase";
import Ratio from "./pages/Ratio";
import Report from "./pages/Report";
import Signoff from "./pages/Signoff";
import SignIn from "./pages/SignIn";
import Weights from "./pages/Weights";

const SCREENS: Record<string, (p: { run: Run }) => JSX.Element> = {
  checks: Checks, weights: Weights, ratio: Ratio, signoff: Signoff, report: Report,
};
const defaultScreen = (run: Run) => (run.gate2 ? "report" : run.gate1 ? "ratio" : "checks");

function NotFound() {
  return (
    <Layout current="case">
      <PageHead title="Not found" lead="This page doesn't exist, or the run or case file isn't in this browser. Runs and cases are kept in this browser only." />
      <div><Button to="/cases">Find a case</Button></div>
    </Layout>
  );
}

/** Everything after sign-in needs a session; otherwise go back to the sign-in and KYC step. */
function Protected({ children }: { children: ReactNode }) {
  const session = useSession();
  return session ? <>{children}</> : <Navigate to="/" replace />;
}

/**
 * The sign-in and KYC page. Signed-in people go straight to finding a case, unless they came from
 * Create new case, in which case they confirm sign-in and KYC first.
 */
function Entry() {
  const session = useSession();
  const location = useLocation();
  const newCase = !!(location.state as { newCase?: boolean } | null)?.newCase;
  if (session && !newCase) return <Navigate to="/cases" replace />;
  return <SignIn newCase={newCase} />;
}

function RunRoute() {
  const { id, screen } = useParams();
  const run = useRun(id);
  if (!run) return <NotFound />;
  if (!screen) return <Navigate to={`/run/${run.id}/${defaultScreen(run)}`} replace />;
  // A failed check holds back the later steps: send the person back to Checks and values to correct the data.
  if (screen !== "checks" && !checksPassed(run)) return <Navigate to={`/run/${run.id}/checks`} replace />;
  const Screen = SCREENS[screen];
  if (!Screen) return <NotFound />;
  // Ratio and sign-off open only after Gate 1, as in the engine.
  if ((screen === "ratio" || screen === "signoff") && !run.gate1) return <Navigate to={`/run/${run.id}/weights`} replace />;
  return <Screen key={screen} run={run} />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Entry />} />
      <Route path="/cases" element={<Protected><FindCase /></Protected>} />
      <Route path="/case/:caseId" element={<Protected><CaseFile /></Protected>} />
      <Route path="/run/:id" element={<Protected><RunRoute /></Protected>} />
      <Route path="/run/:id/:screen" element={<Protected><RunRoute /></Protected>} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
