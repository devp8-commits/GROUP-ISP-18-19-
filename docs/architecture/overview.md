# Architecture overview

The project has two layers:

1. **Valuation engine (built):** plain Python that reads input files, values both companies, computes the swap ratio and builds the draft report. Deterministic: same inputs, same output.
2. **Agent layer (planned):** an LLM that calls the engine as tools, explains the assumptions and writes the report text. See [design/agent-layer.md](../design/agent-layer.md).

This page covers the engine as it is in the code today, and where the agent layer plugs in.

## Data flow

```mermaid
flowchart LR
    subgraph data["data/"]
        A[company_a.json]
        B[company_b.json]
        P[peers.csv]
        W[weights.json]
    end

    subgraph src["src/"]
        V["valuation.py<br/>5 methods per company"]
        S["swap_ratio.py<br/>weighting, ratio, checks"]
        R["report.py<br/>build_report() → text"]
    end

    M[main.py] --> OUT[reports/swap_ratio_report.md]

    A & B --> V
    P --> V
    V --> S
    W --> S
    S --> R
    V --> R
    R --> M
```

`main.py` loads the four input files, calls `build_report()`, writes the report and prints the ratio. `report.py` returns text and writes nothing itself, so tests can check the report without touching disk.

## Modules

| Module | Responsibility | Main functions |
|---|---|---|
| `src/valuation.py` | One function per valuation method. Each returns `(value per share in INR, workings text)`. | `market_price`, `ccm`, `dcf`, `ecv`, `nav`, `value_company`, `load_peers` |
| `src/swap_ratio.py` | Combine method values with weights, compute the ratio, check the two companies' assumptions against each other. | `weighted_value`, `swap_ratio`, `consistency_checks` |
| `src/report.py` | Assemble the six-section draft report from the values, weights and checks. | `build_report`, `base_ratio`, `per_ten` |
| `src/ingest.py` | Read uploaded files: company workbook, NSE/BSE price CSV (VWAP, frequency test), peers CSV. Collects every problem; never guesses. | `build_company`, `read_peers`, `market_from_prices` |
| `src/weight_advisor.py` | Suggest each company's method weights from its facts, with reasons, confidence and what would change them. | `suggest`, `suggest_pair`, `advice_markdown` |
| `src/fairness_review.py` | AI fairness review: checks, verdict, confidence, questions; fairness-opinion layout. | `review`, `review_markdown` |
| `src/valuer_report.py` | The draft in the registered valuer format (Rule 8(3), exchange computation table). | `build_valuer_report`, `simple_ratio` |
| `app.py` | Local web app: upload, automatic run, gate 1 weights approval, report details, gate 2 sign-off, downloads. Saves runs in `runs/<id>/`. | `run_pipeline`, `approve_weights`, `sign_off`, `make_server` |
| `templates/make_templates.py` | Builds the Excel template and sample upload files from the same field list `ingest.py` reads. | `main` |
| `main.py` | Entry point for the sample data: file I/O only. | `main` |
| `tests/` | 43 standard-library unit tests; `support.py` holds shared helpers and a fixed report date. | |

## Key contracts

**Method result.** Every method returns a tuple `(value, workings)`. `value` is `None` when the method does not apply (an infrequently traded share's market price). `workings` is a human-readable line showing the inputs and arithmetic, and goes straight into section 5 of the report. This is how every number stays traceable.

**Weights.** A weight set maps each of `market, ccm, dcf, ecv, nav` to a fraction. `weighted_value` raises `ValueError` if a set does not add up to 1. If the market value is `None`, its weight moves to CCM. `weights.json` holds one `base` set plus named `scenarios` for sensitivity.

**Ratio direction.** `swap_ratio(value_a, value_b) = value_b / value_a`: shares of A (transferee, issues shares) for each share of B (transferor, merges in). The report states it per 10 shares of B.

**Units.** Company-level amounts are INR crore; share counts are crore shares; per-share values are INR.

## Input files

| File | Contents |
|---|---|
| `company_a.json`, `company_b.json` | Name, role, valuation date, face value, shares, VWAP, EBITDA, net debt, balance sheet items for NAV, PBT history and adjustments for ECV, FCF forecast, WACC, terminal growth |
| `peers.csv` | `peer, ev_ebitda`; the median multiple is used |
| `weights.json` | `base` weights and `scenarios` |

## Report sections

1. Consistency checks
2. Value per share by method
3. Recommended share exchange ratio (base weights), with the range across scenarios
4. Sensitivity to method weights
5. Workings, traced to input files
6. Decisions left to the valuer

## Design principles

- **Deterministic numbers.** All arithmetic is in plain Python functions. The planned LLM layer calls them; it does not do maths itself ([ADR 0004](../decisions/0004-deterministic-engine-llm-orchestrates.md)).
- **Standard library only.** No packages to install, so every team member can run it ([ADR 0002](../decisions/0002-python-standard-library-only.md)).
- **Pure core, thin edges.** Methods and report building take data and return data; only `main.py` touches files.
- **Rules follow the course notes.** Method rules come from the FAC 112 notes ([ADR 0003](../decisions/0003-fac112-notes-as-method-rulebook.md)).

## Upload flow (built)

```mermaid
flowchart LR
    U[Analyst uploads<br/>2 workbooks, 2 price CSVs, peers CSV] --> I[ingest.py<br/>validate, VWAP, frequency test]
    I -->|problems| U
    I --> E[Engine<br/>valuation.py + swap_ratio.py]
    E --> R1[valuer_report.py<br/>draft report]
    E --> R2[report.py<br/>workings]
    R1 --> G1{{Gate 1: valuer approves weights}}
    G1 --> D[Report details<br/>fill TO COMPLETE items]
    D --> G2{{Gate 2: valuer signs off ratio}}
    G2 --> F[Signed report.md]
```

## Where the agent layer plugs in

The agent will sit in front of the engine, in place of `main.py`:

```mermaid
flowchart LR
    U[Analyst / valuer] <--> AG[Agent layer<br/>LLM + tool calls]
    AG -->|tool calls| ENG[Valuation engine<br/>src/]
    ENG -->|values + workings| AG
    AG --> DR[Draft report]
    DR --> U
```

The engine functions become tools with the same contracts. Details in [design/agent-layer.md](../design/agent-layer.md).

## Known limits

- The engine reads dicts; uploads come in through `src/ingest.py` (Excel workbook and NSE/BSE CSV), the sample data through JSON.
- No LLM yet: the report text is template-based. The agent layer would add explanations on top.
- One merger of two companies at a time.
- Rules not yet modelled are listed in [valuation-rules.md](../valuation-rules.md).
