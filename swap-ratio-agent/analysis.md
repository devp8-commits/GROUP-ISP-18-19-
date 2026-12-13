# Analysis: spec, plan, tasks and constitution (before build)

Read-only check, as `/speckit-analyze` does. It lists gaps and contradictions. Each finding has a decision. Nothing is built yet.

| # | Severity | Finding | Decision |
|---|---|---|---|
| 1 | Critical | The first draft of the spec asked for VWAP but gave no volume field. VWAP cannot be computed from closing prices alone. | Fixed: MUST 1 now requires daily traded volume. Task 2 tests it. |
| 2 | High | The ratio direction was not defined. "Swap ratio" can mean shares of acquirer per target share, or the reverse. | Fixed: MUST 5 states it as new acquirer shares per 1 target share. |
| 3 | High | Constitution says "never output a ratio without a trace", but no task tests the trace on the sensitivity table. | Partly fixed: Task 5 tests the trace on each output line. Still open: Task 4 should also test that each sensitivity row shows the weights used. Add that when building. |
| 4 | Medium | Using book NAV for a listed company may conflict with Indian valuation rules, which may expect market-based values for listed companies. | Not fixed in code. Open question for a registered valuer, recorded in `plan.md` risks. Method choice stays with the human. |
| 5 | Medium | Plan says "no research, no extra documents", so the spec cannot cite regulations. | Accepted. Regulation checks are a limit in the constitution, to be done by a person. |
| 6 | Low | Tasks list five tasks. The course rule is at most four per demo. | Accepted: this feature needs five small steps. Revisit if the build runs long. |
| 7 | Low | No test for a company with negative net assets beyond the NAV error. | Covered by MUST 8 (NAV zero or negative is rejected). Add a unit test in Task 2. |

## Contradictions checked

- Constitution "a person decides" vs spec MUST 4 (agent computes with human weights): consistent. The agent calculates, the human sets weights.
- Spec MUST NOT 2 (agent never picks weights) vs sensitivity table (shows all splits): consistent. The table shows the effect, it does not recommend.
- Spec OUT OF SCOPE (no signatures) vs constitution LIMITS (draft for a registered valuer): consistent.

## Open for you

- Finding 4 needs a conversation with a registered valuer or a merchant banker before any real use.
- The clarification answers in `spec.md` are my assumptions. Confirm or change them before `/speckit-plan`.
