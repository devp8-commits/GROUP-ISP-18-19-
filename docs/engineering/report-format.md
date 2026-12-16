# Report format

The app produces two reports for each run:

| Report | Code | Purpose |
|---|---|---|
| **Share exchange ratio report** (`report.md`, `reports/share_exchange_ratio_report.md`) | `src/valuer_report.py` | The draft in the format registered valuers use. This is what the valuer reviews and signs. |
| Workings report (`workings.md`, `reports/swap_ratio_report.md`) | `src/report.py` | The team's internal working draft: checks, values, sensitivity, workings. Unchanged; its tests still guard it. |

## Where the format comes from

1. **Rule 8(3), Companies (Registered Valuers and Valuation) Rules, 2017.** Lists 12 things a valuation report must state: (a) background of the asset, (b) purpose and appointing authority, (c) identity of the valuer and other experts, (d) disclosure of interest or conflict, (e) dates of appointment, valuation and report, (f) inspections and investigations, (g) nature and sources of information, (h) procedures and valuation standards, (i) restrictions on use, (j) major factors, (k) conclusion, (l) caveats, limitations and disclaimers.
2. **The stock exchanges' "Computation of Fair Share Exchange Ratio" table** (NSE circular of 1 June 2017, kept in the SEBI master circular on schemes of arrangement). It gives, for each company, a value per share and weight for each of the asset, income and market approaches, then the relative value per share and the exchange ratio, rounded off.
3. **Published share exchange ratio reports** from Indian mergers, which follow roughly this order: background, scope and purpose; share capital; sources of information; procedures; approach and methodology (each method used or not, with reasons); basis and computation; recommendation; scope limitations and disclaimers.

## Sections

| Section | Rule 8(3) item |
|---|---|
| Header table: addressees, valuer and IBBI no., appointing authority, dates | (b), (c), (e) |
| 1. Background, purpose and scope (scheme under sections 230–232, company descriptions, relative value on going-concern premise, valuer and experts, interest) | (a), (b), (c), (d) |
| 2. Share capital | (a) |
| 3. Sources of information (uploaded files, peers) | (g) |
| 4. Procedures and valuation standards (ICAI Valuation Standards 2018, consistency checks, inspections) | (f), (h) |
| 5. Valuation approach and methodology: each method adopted or not, with the reason | (h) |
| 6. Major factors that influenced the valuation | (j) |
| 7. Computation of fair share exchange ratio (exchange table format) | (k) |
| 8. Recommendation ("X equity shares of A of ₹FV each fully paid up for every Y equity shares of B of ₹FV each fully paid up") | (k) |
| 9. Restrictions on use | (i) |
| 10. Caveats, limitations and disclaimers | (l) |
| Annexures: 1 sensitivity, 2 workings, 3 Rule 8(3) checklist, 4 approvals, 5 AI weight suggestions, 6 AI fairness review | |

## Rounding the ratio

By default the ratio fixes one side at 1000 shares, as in real filings: "1000 equity shares of A for every N equity shares of B" (`ratio_per_1000`), with fractions consolidated to a trustee ([ADR 0010](../decisions/0010-real-practice-pricing-and-ratio-format.md)). The smallest whole-number ratio within 0.25% (`simple_ratio`, [ADR 0007](../decisions/0007-report-in-registered-valuer-format.md)) is still available with `ratio_style="simple"`. The valuer can enter a different final ratio at sign-off.

## Weights, AI suggestions and AI fairness review

- Each company can have its own weights; section 7's table and Annexure 1 show both.
- Section 5 gives, for each method and each company, the reason for its weight. Where the valuer changed a suggested weight, it says so.
- **Annexure 5: AI weight suggestions**: the suggestion for each company with reasons, confidence and what would change it.
- **Annexure 6: AI fairness review**: findings, verdict, confidence and questions, laid out like a fairness opinion and labelled as not the statutory opinion ([ADR 0009](../decisions/0009-ai-fairness-review-not-statutory-opinion.md)).

## Gaps and sign-off

Facts the input files can't supply (valuer identity, appointment date, conflicts, inspections, business descriptions) appear as `[TO COMPLETE]`. The web app has a "Report details" form for them, and sign-off is refused while any remain. Reasons for a nil-weight method other than NAV are also left to the valuer.
