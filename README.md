# Swap-Ratio Valuation Agent (M&A)

An AI agent and app that helps a registered valuer (IBBI, Section 247 Companies Act 2013) prepare a share swap-ratio valuation for an Indian merger. The engine values two companies with four methods (market price, comparable companies, DCF, net asset value), shows how method weights change the swap ratio, checks the inputs for consistency, and drafts the report. **The AI never signs; the valuer sets the weights and signs.**

Course: Reimagining Finance with Agentic AI (Ahmedabad University), Independent Study Period, December 2026.

## Team Members
- Dev Patel
- Krish Patel
- Dakshil Shah
- Daksh Patel

## Data
**Synthetic only.** No real company data, no live exchange or MCA feeds (constitution principle V; decision 0003). Every company is named `SYNTH-...`. The earlier starter data (made-up "Ltd" companies with exchange-style price fields) was removed.

## Where things are
- `.specify/memory/constitution.md`: the project's rules. Read before any change.
- `CLAUDE.md`: rules for the coding assistant.
- `PLAN.md`: the master project plan, session by session.
- `specs/NNN-name/`: one folder per feature (`spec.md`, `plan.md`, `tests.md`).
- `decisions/`: numbered decision records.
- `engine/valuation/`: the deterministic valuation engine (no AI calls).
  - `dcf.py`: DCF value of one company (feature 001).
  - `methods.py`: market price, comparables, NAV (feature 002).
  - `swap_ratio.py`: weights, weighted values, swap ratio, sensitivity, consistency checks (feature 002).
- `tests/`: tests. `tests/data/` holds the synthetic inputs.
- `research/India_MA_Valuation_Agent_Research.pptx`: the approved research deck.
- `ideas.md`: the four idea cards.

## Features
| Feature | Status |
|---|---|
| 001 DCF valuation of one company | Built; 15 tests |
| 002 Swap ratio from four methods | Built; 18 tests. Spec and plan awaiting team review |
| 003 Draft report with source appendix | Not started |
| Agent layer (tools, guard, evals) | Not started |
| Unlisted target (no price series) | Not started; needs a decision record |

## How to run the tests
Needs Python 3.11 or later.
```
pip install -r requirements.txt
python -m pytest
```
The engine has no command-line interface yet. Calls are made from Python, for example `engine.valuation.swap_ratio.swap_ratio(...)`, with the inputs in `tests/data/synth_ab.py` as the example.

## Next steps
- Feature 003: draft share exchange ratio report with a source appendix; every number traced to an engine step.
- Agent layer: an LLM reads the inputs, calls the engine through tools, explains the assumptions and drafts text; a guard blocks any number not in engine output.
- Unlisted target: a decision record and spec for how the market-price method applies.
- Team review of the constitution, specs 001 and 002, and decision 0003 before merging to `main`.
