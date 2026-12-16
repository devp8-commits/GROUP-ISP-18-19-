# Agent layer design

**Status: Proposed.** This is the plan for the "Add the agent layer" item in the README's Next Steps. Nothing here is built yet; the team should review it and turn the open questions into ADRs.

## Goal

Turn the valuation engine into an agent an analyst can work with: it reads the inputs, runs the valuation tools, explains the assumptions in plain words, and writes the report text, while the registered valuer keeps every judgement call.

## Ground rules

1. **The LLM never does arithmetic.** Every number comes from a tool result. The LLM chooses which tools to call and writes words around the numbers ([ADR 0004](../decisions/0004-deterministic-engine-llm-orchestrates.md)).
2. **The valuer decides.** Weights, key assumptions and the final ratio need an explicit human approval step ([ADR 0005](../decisions/0005-human-valuer-signs-off.md)).
3. **Everything is traceable.** Each number in the report links back to an input field or a workings line.
4. **Draft, not opinion.** Every output says it is a draft for review by a registered valuer.

## Tools

Each tool wraps an existing engine function, so the contracts in [architecture/overview.md](../architecture/overview.md) stay the same.

| Tool | Wraps | Input | Output |
|---|---|---|---|
| `load_inputs` | file loading in `main.py` | paths to the two companies, peers and weights | parsed inputs, or a list of missing / invalid fields |
| `value_company` | `valuation.value_company` | one company, peers | value and workings per method |
| `check_consistency` | `swap_ratio.consistency_checks` | both companies | list of issues |
| `compute_ratio` | `weighted_value` + `swap_ratio` | both companies' values, one weight set | weighted values and ratio |
| `run_scenarios` | same, over `weights.json` scenarios | values, all weight sets | ratio per scenario, low and high |
| `build_report` | `report.build_report` | everything above | report Markdown |
| `ask_valuer` | new | a question and the options | the valuer's answer (blocks until answered) |

Later tools (from the roadmap): `read_excel_financials`, `read_share_prices`.

## Flow

```mermaid
flowchart TD
    S[Analyst gives input files] --> L[load_inputs]
    L -->|missing or invalid fields| Q1[ask_valuer: fix inputs]
    Q1 --> L
    L --> C[check_consistency]
    C -->|issues found| Q2[ask_valuer: accept or fix each issue]
    Q2 --> C
    C --> V[value_company x 2]
    V --> X[Explain method results and unusual values]
    X --> G1{{Gate 1: valuer approves weights and assumptions}}
    G1 -->|changes| V
    G1 -->|approved| R[compute_ratio + run_scenarios]
    R --> D[build_report + LLM writes narrative]
    D --> T[Traceability check]
    T -->|fails| D
    T --> G2{{Gate 2: valuer reviews draft and signs off}}
    G2 -->|changes| D
    G2 -->|signed off| F[Final draft saved]
```

### Steps in words

1. **Load and validate.** Missing fields or wrong units go back to the analyst. The agent does not guess inputs.
2. **Consistency checks.** Each issue (different valuation dates, WACC gap above 3 points, WACC not above growth) is shown with what it means. The valuer accepts it with a reason or fixes the input.
3. **Value both companies.** The agent explains each method's result and points out anything unusual, such as DCF far above the other methods or an infrequently traded share moving its weight to CCM.
4. **Gate 1: weights and assumptions.** The agent shows the base weights and the scenarios. It may describe what the FAC 112 notes say (NAV nil weight for a going concern), but the valuer chooses.
5. **Ratio and sensitivity.** Computed by tools only.
6. **Draft.** `build_report` produces the tables and workings; the LLM adds short narrative: summary, why NAV has nil weight, what drives the range across scenarios.
7. **Traceability check.** Before the draft is shown, code checks that every number in the LLM's text matches a number in the tool outputs (after rounding). If one does not, the narrative is regenerated or the sentence is dropped.
8. **Gate 2: sign-off.** The valuer reviews the draft. The agent records who approved what and when in the report's decisions section.

## What the LLM writes, and what it doesn't

| LLM writes | LLM does not write |
|---|---|
| Plain-language summary of the result | Any number not returned by a tool |
| Explanation of each method's result | The weights or the final ratio |
| Why the range across scenarios is wide or narrow | Changes to input data |
| Questions to the valuer about issues | "Fair" or "recommended" without the valuer's approval |

## State kept during a run

- Input file paths and a hash of each file, so the report can show exactly which inputs it used.
- Tool calls and results, in order.
- Valuer decisions: weights chosen, issues accepted with reasons, sign-off.

This log becomes an appendix to the report, which helps both traceability and marking.

## Failure handling

| Situation | Agent behaviour |
|---|---|
| Input field missing or wrong type | Stop and ask; never fill in a value |
| Weights do not add up to 1 | Tool raises an error; agent shows it and asks for corrected weights |
| WACC not above terminal growth | Flag as a blocking issue; DCF cannot be trusted |
| LLM text contains an untraced number | Regenerate, then drop the sentence if it fails again |
| Valuer does not answer a gate | Run stays paused; nothing is marked final |

## Testing the agent

- **Engine tests stay as they are** (43 unit tests).
- **Tool tests:** each tool wrapper returns the same values as the function it wraps.
- **Scenario tests on made-up data:** planted problems (mismatched valuation dates, WACC below growth, missing EBITDA, infrequently traded share) must each be caught and raised to the valuer.
- **Traceability test:** a narrative with a made-up number must fail the check.
- **Format check:** compare the draft against public swap-ratio reports from past Indian mergers.

## Open questions for the team

1. Which LLM and SDK do we use, and does it support tool calling well? (Becomes an ADR.)
2. Interface: command line chat first, or a simple web page?
3. Do we keep `main.py` as a non-agent path for tests and demos? (Suggest yes.)
4. How much narrative does the report need, and in which sections?
5. How should the valuer's sign-off be recorded: name and date in the report, or a separate file?
