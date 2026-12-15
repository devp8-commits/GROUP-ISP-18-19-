# Build plan: Swap-ratio valuation agent and app

Status: draft for team review. Based on the approved research deck (`research/India_MA_Valuation_Agent_Research.pptx`, on branch `claude/india-ma-valuation-agent-cef54d`) and the green flag from our faculty mentor. Sir asked us to research further and build an AI agent and an app.

## 1. Goal

Build a working prototype that helps a registered valuer (IBBI, Section 247 Companies Act 2013) prepare a share swap-ratio valuation for an Indian merger:

1. The **agent** reads both companies' inputs, runs several valuation methods, tests how weights change the swap ratio, checks the inputs for consistency, and drafts a report with every number traced to its source.
2. The **app** is where the valuer uploads data, sets assumptions and weights, sees the sensitivity table, reviews the draft, and exports it with an audit trail.

The AI never signs. The registered valuer decides the weights and assumptions and signs the report. Every design choice below follows from that rule.

## 2. What the research tells us to build

| Finding (from the deck) | Design consequence |
|---|---|
| Swap ratios get challenged; the Philips case had Rs 740 vs Rs 4,605–6,119 per share, both DCF (slide 7) | Show a sensitivity table and a documented assumption for every number. One ratio alone is not enough. |
| The real cost is delay and rework, not the fee (slide 6) | Optimise for a first draft in hours, with traceable numbers, not for cheap pricing. |
| No competitor found with a swap-ratio flow or IBBI sign-off (slides 8–9) | The swap-ratio step and the sign-off trail are the differentiator. Build these first. |
| Only IBBI-registered valuers can sign (slide 3) | Human sign-off is a hard gate. Audit log of who changed what. |
| Pannalal Bhansali v. Bharti Telecom (Mar 2026): valuation report not mandatory for capital reduction under s.66 (new finding, not in the deck) | Target merger/amalgamation schemes first, where a swap-ratio report is required. Re-check before the final presentation. |
| Corporate Laws (Amendment) Bill 2026 would lower approval thresholds, still a bill (slide 12) | Do not build the product on it. Keep the rules module configurable. |

## 3. Scope

**In scope (MVP)**
- Two companies, one merger, one swap ratio.
- Four methods from the deck: DCF, comparable multiples, NAV, market price (averaged).
- Weight sliders with a sensitivity table of swap ratio against weights.
- Consistency checks: same valuation date, same currency, same share count basis, net debt treated the same way in both companies.
- Draft report (docx or PDF) with an appendix listing every input and its source.
- Audit log: each input change, weight change and sign-off with a time stamp.
- Synthetic data only. No real company data.

**Out of scope (for now)**
- Real company data, live MCA/NSE/BSE feeds.
- NCLT filing or e-filing.
- Fairness opinions, tax or FEMA valuations.
- Multi-user roles beyond "valuer" and "reviewer".
- Any production hosting or payment.

## 4. Architecture

```
          +------------------------------+
  Inputs  |  App (Streamlit, Python)     |  upload CSV/XLSX, weights, notes,
--------->|  - inputs, weights, review   |  review draft, sign-off button
          |  - sensitivity table, audit  |
          +--------------+---------------+
                         |
                         v
          +------------------------------+
          |  Valuation engine (Python)   |  deterministic: DCF, multiples,
          |  - all numbers computed here |  NAV, market price, swap ratio,
          |  - unit tests against hand   |  sensitivity grid, consistency checks
          |    calculations              |
          +--------------+---------------+
                         |  results as structured JSON
                         v
          +------------------------------+
          |  Agent (Claude API, tool use)|  calls engine tools, explains
          |  - plans the run             |  breaks in consistency, drafts the
          |  - explains results          |  report text. Never invents a number:
          |  - drafts report text        |  every figure must come from the engine.
          +--------------+---------------+
                         |
                         v
          Draft report (docx/PDF) + audit log (SQLite)
```

**Key rule:** the engine computes numbers, the agent explains them. If the agent's text contains a number that is not in the engine output, the check fails and the draft is blocked. This is one of the first tests we write.

**Tech stack (proposed)**
- Python 3.11+, pandas, numpy, pytest.
- Streamlit for the app (fastest to a working screen for a student team). Revisit only if we need multi-user login.
- Claude API with tool use for the agent (a current Claude model, chosen at build time).
- SQLite for the audit log. python-docx for the report.
- GitHub for code; one folder per part: `engine/`, `agent/`, `app/`, `data/synthetic/`, `tests/`.

## 5. The agent: tools and behaviour

Tools the agent may call (all wrap engine functions):
1. `load_inputs(company, file)`: reads and validates a company's financials and share prices.
2. `run_valuation(company, methods, weights)`: returns value per method and the blended value.
3. `compute_swap_ratio(value_a, value_b, shares_a, shares_b)`: returns the ratio.
4. `sensitivity(weight_grid)`: returns the swap ratio across weight combinations.
5. `check_consistency()`: returns a list of mismatches, each with a severity.
6. `draft_section(section_name)`: returns report text that cites engine output IDs.

Agent rules:
- Ask the valuer before choosing weights. Never pick them silently.
- Report every consistency mismatch, even when the run continues.
- Flag when the sensitivity range is wide (for example, the ratio moves by more than 10% across plausible weights), with a note that the report must explain why.
- Stop and ask if an input is missing. Do not fill it in.

## 6. The app: screens (MVP)

1. **Setup:** valuation date, currency, two company names, upload files.
2. **Inputs review:** table of each input with its source file and a validation status.
3. **Methods and weights:** sliders per method, default equal weights, shown with a warning that the valuer must set them.
4. **Result:** value per method, blended value, swap ratio, and the sensitivity heatmap.
5. **Consistency:** list of checks with pass, warn or fail.
6. **Draft report:** agent-written sections next to the engine numbers they cite; the valuer edits and approves each section.
7. **Sign-off and audit:** approve button (valuer name and registration number as text), export, audit log view.

## 7. Data

- Two synthetic companies, A (acquirer, listed) and B (target, unlisted), with 3 years of financials, 1 year of daily share prices for A, and a fixed set of peer multiples.
- Known answers: each test case has a hand-computed swap ratio, so the engine is checked against numbers we worked out ourselves.
- Optional: one past Indian swap-ratio report as a format example. Only the public structure, no copied text.

## 8. Quality checks

- **Unit tests:** each method against hand calculations (target: all passing before the app is built on them).
- **Consistency tests:** deliberately broken inputs (different dates, mismatched share counts) must be caught.
- **Agent tests:** a fixed set of prompts; the draft must cite only engine IDs and must not contain numbers outside the engine output.
- **Usability test:** two or three people in the team walk through a case, timed. Target: the full run under 30 minutes with the synthetic data.

## 9. Timeline (assumed 10 weeks; adjust to the college calendar)

| Weeks | Work | Done when |
|---|---|---|
| 1 | Research follow-up: count IBBI SFA valuers, confirm the RVO and SEBI points, check the Philips appeal, read the primary sources on sebi.gov.in and mca.gov.in | Research note in repo; deck corrected |
| 2 | Synthetic data, engine: DCF, multiples, NAV, market price | Unit tests passing |
| 3 | Swap ratio, sensitivity grid, consistency checks | Known test cases match |
| 4 | Agent: tools wired to engine; number-check guard | Agent tests passing |
| 5 | App skeleton: setup, inputs, weights, results | Clickable run end to end |
| 6 | Sensitivity heatmap, consistency screen | Screens reviewed by team |
| 7 | Draft report generation, appendix of sources | Draft docx exported |
| 8 | Sign-off, audit log, export | Full flow works |
| 9 | Usability test with teammates; fix issues | Test notes written |
| 10 | Final report, demo, slides | Presented to sir |

Checkpoint with sir after week 3 (engine working) and week 7 (draft report). Go/no-go on the next phase based on the valuer interviews from the deck's next steps (5–10 valuers).

## 10. Team split (4 members)

Suggested, to be agreed by the team:
- **Member 1 (engine):** valuation methods and swap ratio, unit tests.
- **Member 2 (agent):** tool definitions, number-check guard, prompts and agent tests.
- **Member 3 (app):** Streamlit screens, sensitivity heatmap, audit log.
- **Member 4 (data and report):** synthetic data sets, consistency checks, report template, research follow-ups and the valuer interviews.

Everyone reviews everyone's pull requests. Each member keeps the team log in `LOG.md`.

## 11. Risks and what we do

| Risk | What we do |
|---|---|
| The agent invents or changes numbers | Engine computes; number-check guard blocks drafts with unknown numbers |
| Scope creep into real data or NCLT filing | Out of scope list above; sir approves any change |
| Regulatory facts change (RVO rule, SEBI letter, Bill) | Rules kept in a config file with source and date; re-check before the final demo |
| Weak evidence for market size or buyers | Keep the deck's "estimate" tags; interview valuers in week 9 |
| Team unfamiliar with Git or Python | Week 1 setup session for all members; shared branch rules |

## 12. Open questions for sir

1. Should the MVP cover only share-swap mergers under Sections 230–232, or also reductions of capital?
2. Is Streamlit acceptable for the app, or is a web framework required?
3. Which model provider and budget should the agent use? (We plan the Claude API.)
4. Can we interview one or two registered valuers through the college network?
5. Do we present a working demo, a recorded demo, or both at the end?
