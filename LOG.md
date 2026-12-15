# Team log

## Session 1 (10 Dec 2026)
- Built: team repository on GitHub, README with team members and ideas, ideas.md with three idea cards (chargeback evidence agent, M&A due-diligence red-flag agent, settlement reconciliation agent).
- Stuck on: setting up Git, GitHub CLI, the Claude app and Python on our laptops; adding all four members as collaborators.
- Decided: shortlist of three finance agent ideas; reconciliation is a backup because the market is crowded. Final pick to be agreed as a team.

## Session 2 (15 Dec 2026)
- Decided: final project idea is the swap-ratio valuation agent (Idea 4).
- Built: README updated with the final idea and project objectives; ideas.md marks Idea 4 as the final choice.
- Built: starter code with made-up data for two companies, four valuation methods (market price, comparables, DCF, NAV), weight scenarios, consistency checks and a generated draft swap ratio report.

## Follow-up (15 Dec 2026)
- Built: removed the earlier made-up data, `src/`, `main.py` and the old report. Brought the spec-kit setup from the feature branch into the project: constitution, CLAUDE.md, PLAN.md, decisions 0001 and 0002, feature 001 (DCF, 15 tests) and the research deck.
- Built: feature 002, swap ratio from four methods (market price, comparables, DCF, NAV), with weight scenarios, consistency checks and 18 tests on synthetic data (`SYNTH-ACQUIRER`, `SYNTH-TARGET`). All 33 tests pass.
- Decided: decision 0003. Both synthetic companies are listed in the MVP; the unlisted target is deferred.
- Stuck on / open: the spec and plan for 002 are drafts awaiting team review and professor approval (constitution principle III). The session numbering in this log differs between branches; to be settled with the team.
