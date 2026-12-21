# Team log

## Session 1 (10 Dec 2026)
- Built: team repository on GitHub, README with team members and ideas, ideas.md with three idea cards (chargeback evidence agent, M&A due-diligence red-flag agent, settlement reconciliation agent).
- Stuck on: setting up Git, GitHub CLI, the Claude app and Python on our laptops; adding all four members as collaborators.
- Decided: shortlist of three finance agent ideas; reconciliation is a backup because the market is crowded. Final pick to be agreed as a team.

## Session 2 (15 Dec 2026)
- Decided: final project idea is the swap-ratio valuation agent (Idea 4).
- Built: README updated with the final idea and project objectives; ideas.md marks Idea 4 as the final choice.
- Built: starter code with made-up data for two companies, four valuation methods (market price, comparables, DCF, NAV), weight scenarios, consistency checks and a generated draft swap ratio report.

## Cloud save (21 Dec 2026)
- Built: every case, weight, gate approval, decision log entry and uploaded file is saved to the signed-in valuer's Supabase account (tables fv_cases and fv_files, private storage bucket case-files, row-level security so each user sees only their own). Cases kept only in a browser move to the account at the next sign-in.
