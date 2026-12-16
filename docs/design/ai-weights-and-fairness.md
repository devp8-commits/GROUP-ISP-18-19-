# AI weight suggestions and fairness review

**Status: built (rule-based reasoning); LLM narrative layer still planned.** Code: `src/weight_advisor.py`, `src/fairness_review.py`.

## The idea

1. **Suggest the weights, with reasons.** For each company FinValue reads its facts and says how much each valuation method deserves, why, and what would change the suggestion.
2. **Draft the report in the real format**, with the reasons written into section 5 and the full suggestion in Annexure 5.
3. **Give an AI fairness review** of the resulting ratio, laid out like a merchant banker's fairness opinion (Annexure 6 and a card in the app): findings, a verdict, a confidence level and questions for the valuer.

The Registered Valuer decides the weights and signs off (ADR 0005). The fairness review supports the valuer, the Audit Committee and the merchant banker; it is not the statutory fairness opinion (ADR 0009).

## 1. Weight advisor

Each method gets a score from the company's facts:

| Score | Meaning |
|---|---|
| 3 | strong basis |
| 2 | reasonable basis |
| 1 | weak basis |
| 0 | not usable |

Weights are the scores scaled to 100%, rounded to 5%.

| Method | Facts read | Scoring |
|---|---|---|
| Market price | listed? frequently traded (≥10% of shares in 240 trading days)? | 3 if listed and frequently traded; else 0 |
| Comparable companies | number of listed peers; EBITDA positive? | 0 if fewer than 3 peers or EBITDA ≤ 0; 3 if 5+ peers; else 2 |
| DCF | forecast years; WACC > growth; years of history | 0 if forecast < 3 years or WACC ≤ growth; 1 if history < 3 years; else 2 |
| Earnings capitalisation | years of profit, loss years, volatility | 0 if < 2 years; 1 if any loss or variation > 50%; else 2 |
| Net asset value | fixed assets ÷ total assets; whether earnings methods are weak; property at fair value? | 3 if asset-heavy (≥ 60%); 2 if earnings methods are weak; else 0 (profitable going concern) |

**Regulatory override.** If the issuing company is listed and frequently traded and the other company is unlisted, the shares go to a select group, so SEBI ICDR regulation 164 sets a minimum issue price (higher of the 90- and 10-day VWAPs). The advisor then suggests 100% market price for the issuer, as in real filings.

**Confidence.** High: at least two methods with a reasonable basis and no missing facts. Medium: some facts missing or only one strong method. Low: little usable basis.

**What would change it.** Each missing input that would unlock a method is listed, e.g. "If management provided forecasts of at least 3 years, DCF could carry weight."

## 2. Fairness review

| Check | Severity when it fires |
|---|---|
| Arithmetic and traceability | pass |
| Issuer valued below its SEBI minimum price | **fail** |
| Inconsistent assumptions (dates, currency, growth, WACC gap, forecast period) | major |
| Different bases of value: one company mainly on net assets, the other mainly on market price | major |
| One method carries ≥ 80% of the transferor's value (with ±10% sensitivity of the ratio) | major (minor for the issuer) |
| Adopted methods disagree by more than 3× (2–3×: minor) | major |
| Transferor priced > 1.5× richer than the issuer on earnings or net assets | major |
| Value backed by assets more than earnings (EBITDA < 5% of equity value) | minor |
| Valuer's weights > 30 points away from the suggestion | minor |
| Listed and unlisted company with no marketability discount | minor |

**Verdict:** any fail → *Not fair*; any major → *Fair with reservations*; otherwise *Fair*.
**Confidence:** High, lowered one step per major finding (two per fail) and one more if the weight advice had low confidence.

Each major finding adds a question for the Registered Valuer. The review is recomputed whenever the weights change.

## 3. Real-practice formats used

- **Issuer's market price**: higher of the 90- and 10-trading-day VWAP, computed as total turnover ÷ shares traded when the price file has turnover (as in real pricing certificates).
- **Ratio**: one side fixed at 1000 shares, the other in whole shares (e.g. "1000 shares of A for every 6683 shares of B"); fractions to a trustee. The smallest-whole-number style is still available (`ratio_style="simple"`).
- **Different weights for each company**: real reports often weight the two companies differently (e.g. 100% market price for a listed issuer, 100% NAV for an unlisted asset-heavy transferor).

## What is not built yet

- An LLM that writes the reasons and review in fuller prose, citing the same facts (the numbers and checks stay in code; ADR 0004).
- Reading an annual report PDF directly, fetching prices from BSE/NSE, and proposing peers.
- Discounts for lack of marketability or control.
