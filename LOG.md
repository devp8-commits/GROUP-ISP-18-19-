# Team log

## Session 1 (10 Dec 2026)
- Built: team repository on GitHub, README with team members and ideas, ideas.md with three idea cards (chargeback evidence agent, M&A due-diligence red-flag agent, settlement reconciliation agent).
- Stuck on: setting up Git, GitHub CLI, the Claude app and Python on our laptops; adding all four members as collaborators.
- Decided: shortlist of three finance agent ideas; reconciliation is a backup because the market is crowded. Final pick to be agreed as a team.

## Session 3 (15 Dec 2026)
- Built: project chosen as the swap-ratio valuation agent (Idea 4), based on the approved research deck. Spec Kit set up for Claude Code. Constitution v1.0.0 (draft). Feature 001, DCF valuation of one company: spec with 13 requirements, 9 test cases with expected values (SYNTH-A), and implementation plan. CLAUDE.md with product rules. Decision records 0001 (Spec Kit, spec first) and 0002 (engine computes every number). First Claude skill, check-spec-coverage, which reports any requirement without a test. .gitignore keeps .env out of the public repo.
- Stuck on: the Spec Kit task generator could not find the feature from our branch name, so we pointed it at the feature folder by hand. The task list for feature 001 is not finished. No test code or engine code written yet. Team size (four members, course expects two) still with the professor.
- Decided: spec first, with every requirement proven by a test. The engine does all arithmetic with Decimal, and no AI model is called in the engine. Only synthetic data (SYNTH-A). We use the course stack (FastAPI, React, Supabase, Vercel) instead of Streamlit. Team still to review and approve the constitution, spec and plan.
