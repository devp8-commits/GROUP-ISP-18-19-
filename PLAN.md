# Project plan: Swap-ratio valuation agent and app

Status: draft for team review. Aligned to the course outline and session plan of **Reimagining Finance with Agentic AI** (Prof. Arun Gupta, Ahmedabad University, Independent Study Period, December 2026). Built on the approved research deck (`research/India_MA_Valuation_Agent_Research.pptx`, branch `claude/india-ma-valuation-agent-cef54d`).

## 1. Decisions to confirm with the professor first

1. **Team size.** The outline says teams of **two**. We are four. Options: split into two teams of two, each building a different product, or ask for an exception with one shared product. Until decided, this plan assumes one product with four members.
2. **Project choice.** The outline allows our own finance application, or one of five reserve projects. The swap-ratio agent is our own project, so it must pass the Project Selection and Scoping Clinic (1 hour, outside class) before Session 3.
3. **Course stack.** The course requires Claude Code, Git/GitHub, GitHub Spec Kit, Supabase with pgvector, Pydantic, FastMCP, Docling, Presidio, promptfoo, Langfuse, React, FastAPI, Vercel, PostHog and Gitleaks. This plan uses that stack. It replaces the Streamlit choice in the earlier draft.
4. **Starter repository.** The outline says each team repo is created from the course starter. We do not have that starter yet. Ask for it, or confirm that our repo is acceptable.
5. **Session dates.** The outline gives no calendar dates. Assignment deadlines are "before 9:30 AM on the next class day". We need the dates.

## 2. Product in one line

An agent that helps a **registered valuer** (IBBI, Section 247 Companies Act 2013) prepare a share swap-ratio report for an Indian merger. It runs several valuation methods, shows how weights change the ratio, checks the inputs for consistency, and drafts the report with every number traced to a source. **The AI never signs; the valuer decides the weights and signs.**

Why this fits the course's central challenge (redesigning a workflow across AI, software and a human):

| Part of the workflow | Who does it |
|---|---|
| Reading inputs, running valuation methods, computing the ratio and sensitivity | Code (deterministic, tested) |
| Finding inconsistencies, drafting explanations and report text, citing sources | AI agent (checked by code) |
| Choosing weights and assumptions, reviewing, signing | Registered valuer (human) |

Grounding from the research deck: the Philips India NCLT case (Rs 740 vs Rs 4,605–6,119 per share, both DCF) shows why a sensitivity table and documented assumptions matter; no competitor found offers the swap-ratio flow or IBBI sign-off trail.

## 3. Scope of the MVP

**In:** one merger, two companies (A listed, B unlisted), four methods (DCF, comparable multiples, NAV, market price), weight sensitivity, consistency checks, draft report with source appendix, valuer approve/override, audit trail. Synthetic data only.

**Out:** real company data, live MCA/NSE/BSE feeds, NCLT filing, fairness opinions, tax or FEMA valuations, production hosting beyond the course's Vercel demo.

## 4. Session-by-session plan

The outline's 14 sessions, with what we build in each. Assignments are due before 9:30 AM on the next class day (Session 13: before the Expo).

| Session | Course topic | What we do for our product | Our assignment deliverable |
|---|---|---|---|
| 1 | LLMs vs agents; agentic opportunities in finance | Repo, README, idea cards (done: `ideas.md`, `LOG.md`) | Repo on both laptops, README, 2–3 idea cards, chatbot-vs-agent comparison |
| 2 | Coding agents, costs, project selection | Choose the swap-ratio project; competitor check (start from deck slides 8–9, verify each); rename repo to match the project; start brand kit | Chosen project, one-page problem brief, checked competitor table, brand-kit start |
| Clinic | Project selection and scoping (1 hour, outside class) | Approved problem statement, target user (valuer), workflow, data plan, measure of success | Scope approved by the professor |
| 3 | Spec-driven development (Spec Kit) | Constitution (IBBI sign-off is a hard rule; no secrets; synthetic data only); spec for the valuation engine's DCF feature with numbered requirements, each proven by a test; `CLAUDE.md`; `.env` for keys; first Claude skill | Constitution, `CLAUDE.md`, first feature with passing tests, first decision records, first skill, tag `session-03` |
| 4 | Agent architecture | AI / code / person diagram in Excalidraw; system prompt and context plan; core loop: AI finds contradictions between the two companies' inputs, code checks each citation | Design diagram in project docs, system prompt, core loop logging what AI proposed vs what code enforced |
| 5 | Tools and APIs (MCP), data | Synthetic data for two companies in Indian formats (financials, share prices, MCA master data) behind a swappable data source; read-only MCP tools (`load_inputs`, `run_valuation`, `compute_swap_ratio`); data note on consent, purpose, retention (DPDP Act); work on branches | Synthetic data, data note, two read-only tools, MCP server connected to Claude Code, a merged branch |
| 6 | Documents, data, RAG | Ingest past swap-ratio reports and annual reports (Docling); cited answers; hide PAN, GSTIN and other personal data with Presidio before any AI call; tamper-proof audit record; cite-your-source skill | Document search with cited answers, tamper-proof record, Presidio redaction, cite-your-source skill |
| 7 | Testing and evaluation | 10+ tests (normal, difficult, missing data, tricky); engine tests against hand-computed swap ratios; promptfoo evals: the draft may cite only engine outputs; compare two models on accuracy, cost, speed; CI on GitHub Actions; protected `main`, changes only by reviewed PR | 10+ tests, promptfoo evals, two-model comparison with decision record, passing CI, one reviewed PR |
| 8 | Reliable multi-step workflows | Checkpoints per valuation run; stopping rules (stop and ask if an input is missing; never fill in); handover to the valuer; planted failures (timeouts, missing share-price data); debug one bad answer in five steps; subagents | Checkpoints, stopping rules, handover, planted failures each proven by a test, one debugged answer |
| 9 | Front-end UI and product experience | React, Vite, Tailwind, shadcn/ui over FastAPI. Screens: setup, inputs with validation status, method weights, result and sensitivity table, consistency checks, draft review, approve or override; start the product website (Google Stitch for sketches, PostHog for usage) | Main screens including approve or override, first website, README with screenshots |
| 10 | Packaging and deployment | Deploy on Vercel (UI and backend), Supabase for data and logins; no keys in repo; cost log: hosting and review-time costs, cost per task on two models, price estimate | Live demo on Vercel with Supabase, cost table, price estimate |
| 11 | Security, monitoring, audit | Attack table: prompt injection through uploaded documents, unsafe tool calls, data leakage, excessive permissions; a tested control for each; Langfuse tracing; spending cap in code; Claude Code hooks as rules; Gitleaks scan; redeploy | Attack table with controls, tracing, spending cap, clean Gitleaks scan, redeployed demo |
| 12 | BFSI pilot readiness | Production-readiness review: valuer-facing controls, release and rollback, failure drill; pilot plan with unit economics; licence check (open-source licence); GitHub Release v1.0 with notes; check no secrets or real data in the release | Release v1.0, failure-drill results, pilot plan, finished website, one-page overview |
| 13 | Project feedback | Pitch the app; investor deck (market sizing, traction, funding routes in India); final fixes; investor-ready repo | Feedback changes, investor-ready repo, pitch deck, tag for the Expo version |
| 14 | ISP Expo | Live demo of the working prototype; business value; how it was tested; how it would be piloted | Expo presentation |

**Founder's Corner topics** (taught in class, we apply them): value proposition and a baseline (hours per valuation, error rate), product-led demo, cost and pricing, enterprise sales and pilot economics, DPDP and India data infrastructure.

## 5. Architecture (course stack)

```
 Valuer (browser)
      |
      v
 React + Vite + Tailwind + shadcn/ui  -->  FastAPI (Python, Pydantic models)
                                                |
                     +--------------------------+------------------------+
                     |                                                   |
          Valuation engine (deterministic)                 Agent (Claude API, tool use)
          DCF, multiples, NAV, market price,              plans the run, explains results,
          swap ratio, sensitivity, consistency checks     drafts report text; every figure
          unit-tested against hand calculations           must come from engine output
                     |                                                   |
                     +-------------------+-------------------------------+
                                         |
                    Supabase (Postgres + pgvector for documents, audit log, logins)
                    Presidio (personal data hidden before AI calls), Docling (PDF to text)
                    FastMCP tools, Langfuse tracing, PostHog analytics
                                         |
                     Vercel (hosting), GitHub Actions (CI), Gitleaks (secret scan)
```

**Key rule:** the engine computes numbers; the agent explains them. A guard checks every number in the agent's draft against the engine output and blocks the draft if one is unknown. This guard is one of the first tests.

## 6. Data

- **Synthetic only.** Two made-up companies: A (listed acquirer) and B (unlisted target), three years of financials, one year of daily share prices for A, peer multiples.
- **Known answers.** Each test case has a swap ratio we calculate by hand, so the engine is checked against our own numbers.
- **Public examples.** Public structure of past swap-ratio reports as format examples; no copied text. Public information from the research deck is cited with its source.
- Never use real customer data, confidential data, keys or passwords. Repos are public.

## 7. Team roles (to adjust once the team-size question is answered)

| Role | Owner | Main sessions |
|---|---|---|
| Valuation engine and tests | Member 1 | 3, 5, 7 |
| Agent: tools, prompts, guard, evals | Member 2 | 4, 6, 7, 8 |
| Front end and deployment | Member 3 | 9, 10, 11 |
| Data, research follow-up, pitch and pilot plan | Member 4 | 2, 5, 6, 12, 13 |

Every member reads and reviews the pull requests of others. Every member fills in their part of the reflection sheet.

## 8. Research follow-up (this is part of Sessions 2 and 12)

From the deck's open items and the new checks:

- **Valuer count:** filter the IBBI register by SFA class; the total was not found. Source: [IBBI registered valuers](https://ibbi.gov.in/service-provider/rvs?page=307).
- **RVO capital rule:** confirmed as an MCA amendment (G.S.R. 432(E)), Rs 25 lakh minimum capital, existing RVOs until 31 March 2028. Effective date differs across sources (1 or 5 June 2026): check the gazette.
- **SEBI letter (16 Nov 2026, No. I/25868/2026):** one applicant; informal guidance, not a regulation.
- **Corporate Laws (Amendment) Bill 2026:** still a bill; JPC report presented 3 Aug 2026. Do not build the product on it.
- **Philips India NCLAT appeal:** pending; next hearing 20 Jan 2027. The fair-value figures differ across sources: reconcile before citing.
- **Pannalal Bhansali v. Bharti Telecom (Supreme Court, March 2026):** a valuation report is not mandatory for capital reduction under Section 66. Read the judgment; it weakens the urgency case for that use. Focus the product on schemes of merger (Sections 230–232).
- **Competitors:** no AI swap-ratio tool found in one search. Check again in Session 2 with the course's research method, and open each site.

Correct deck slide 12 (RVO rule and Bill) and slide 7 (Philips figures) before the Session 13 pitch.

## 9. Risks and controls

| Risk | Control | Where |
|---|---|---|
| The agent invents or changes a number | Engine computes; number guard blocks unknown figures | Sessions 4, 7 |
| Prompt injection through an uploaded document | Document text treated as data; tool permissions limited; attack tested | Sessions 6, 11 |
| Personal data leaks to an AI call | Presidio before every AI call; test with sample PAN and GSTIN | Session 6 |
| Keys committed to the public repo | `.env` only; Gitleaks in CI; hooks | Sessions 3, 11 |
| Scope too big for the course calendar | MVP scope in section 3; cut features, not tests | All |
| Regulatory facts change | Rules in a config file with source and date; re-check before Session 13 | Sessions 12, 13 |
| Team of four where the course expects two | Decision in section 1 | Before Session 2 |

## 10. Open questions for the professor

1. Can a four-member team build one product, or must we split into two teams of two?
2. Is the swap-ratio agent accepted as our own project, given the Clinic?
3. Can we have the course starter repository?
4. What are the session dates and assignment deadlines?
5. Is an interview with two or three registered valuers possible through the college network?
