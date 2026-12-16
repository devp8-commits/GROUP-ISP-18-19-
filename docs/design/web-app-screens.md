# FinValue web app screens

The local web app (`app.py`) follows the Figma file **"FinValue – Raw wireframes"**: one screen per step, a stepper across the top and a FinValue panel on the right. ◆ marks the Registered Valuer's approval gates.

| Step | URL | What the screen shows | Right-hand panel |
|---|---|---|---|
| 1 Upload | `/` | The two companies' workbooks and price files, and the peers CSV; sample files | What to upload |
| 2 Checks & values | `/run/<id>/checks` | Checks passed, methods with a value, issues; consistency check table; value per share by method; market price data; workings | Notes on the checks and the spread between methods |
| 3 Approve weights ◆ | `/run/<id>/weights` | For each company: value, AI suggested weight and its reason, the valuer's weight. Totals, relative values and the ratio update live. Gate 1 needs a name and a tick | Each company's suggestion and confidence; what would change it |
| 4 Ratio & fairness | `/run/<id>/ratio` | Ratio as 1000 : N with the wording; range across weight scenarios; AI fairness review (findings, verdict, questions) | Verdict, major findings, which scenario moves the ratio most |
| 5 Details & sign-off ◆ | `/run/<id>/signoff` | Rule 8(3) details still needed for the report; Gate 2 sign-off with the final ratio | Before-you-sign checklist and decision log |
| 6 Report | `/run/<id>/report` | The draft or final report as a page, with downloads and print / save as PDF | — |

## Rules

- A new run opens on screen 2; `/run/<id>` goes to the furthest step reached.
- Screens 4 and 5 open only after Gate 1; until then they redirect to screen 3. The draft report can be read at any time.
- After sign-off every form is disabled and the top bar shows "Signed off · locked".
- The panel is labelled **rule-based**: its notes are worked out from the inputs. A chat box, as in the wireframe, waits for the LLM layer.

## Differences from the wireframe

- Screen 3 shows each company's weights separately, with the AI suggestion and reason on every row (the wireframe had one set of weights).
- Screen 4 adds the AI fairness review, and the ratio uses the 1000 : N format ([ADR 0010](../decisions/0010-real-practice-pricing-and-ratio-format.md)).
- Screen 6 offers print / save as PDF from the browser; .docx and PDF export are not built yet.
