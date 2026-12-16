# Lovable prompt: FinValue front end

Paste everything below the line into a new Lovable project. It rebuilds the FinValue screens (see `web-app-screens.md`) as a clickable React front end with the sample data. It does **not** compute valuations: the Python engine in this repo stays the source of the numbers. The data sits in one file and one service module so the front end can later call a Python API instead.

Lovable cannot import this repo; connecting a Lovable project to GitHub creates a **new** repository. Keep it separate (e.g. `finvalue-frontend`) and link it from this repo's README.

---

Build **FinValue**, a web app that helps a Registered Valuer in India work out the **share exchange ratio** for a merger (amalgamation under sections 230–232 of the Companies Act, 2013). Front end only, with sample data. React + TypeScript + Tailwind + shadcn/ui, React Router.

## Look and feel
- Clean, professional, mostly greyscale like a finance tool: white background, zinc greys, 1px borders, 10px rounded cards, Inter font.
- Accents only for meaning: blue (#1D4ED8) for the two approval gates, green for pass/approved, amber for warnings, red for failures.
- Primary buttons near-black (#18181B) with white text; secondary buttons white with a dark border.
- Desktop first (1280–1440 wide), but it must stack cleanly on a phone: the right panel goes below the main column and wide tables scroll sideways.

## Layout on every screen
1. **Top bar**: a dark square logo with "FV", the word **FinValue**, a divider, then "Share exchange ratio" with "Beta Fabrics Ltd → Alpha Textiles Ltd · valuation date 2026-12-31" below it in grey. On the right, a dashed tag "Draft · the Registered Valuer decides". After sign-off it becomes a green tag "✓ Signed off · locked".
2. **Stepper** (grey band, pill-shaped steps):
   `1 Upload` · `2 Checks & values` · `3 Approve weights ◆` · `4 Ratio & fairness` · `5 Details & sign-off ◆` · `6 Report`.
   The current step is filled black. Completed steps are green outline with ✓. Steps 4 and 5 are greyed out and not clickable until Gate 1 is approved. ◆ means "the Registered Valuer approves here".
3. **Body**: main column on the left and a 330px sticky **right panel**. The panel is titled "FinValue assistant" with a small tag "RULE-BASED", and shows short note cards; a card can have a coloured left edge (green, amber or red). There is **no chat box**.

## Screens and routes

### 1. Upload (`/`)
- Heading "Upload the company files", with a lead line: FinValue runs the checks and five valuation methods, suggests the weights with reasons, works out the ratio, reviews its fairness and drafts the report; the Registered Valuer approves the weights and signs off.
- Three columns:
  - **Transferee company** (issues new shares): a company workbook (.xlsx) and a share price history (.csv), with the note "NSE/BSE download · not needed if unlisted".
  - **Transferor company** (merges in): the same two files.
  - **Peers**: a peer multiples (.csv) with columns peer and ev_ebitda.
  - Each upload is a dashed drop box with a small uppercase label.
- A small grey note: "Rates as 12% · amounts in INR crore · dates YYYY-MM-DD". A collapsible "Report details (optional)" section. Link "Download the company workbook template". Primary button **Run valuation →**.
- A second card "Try it with sample files" with the button **Run with the sample files**, which goes to screen 2 with the sample data below.
- Right panel titled "What to upload" (tag "GUIDE"):
  - One workbook per company from the template.
  - The share price CSV straight from NSE/BSE (skip it for an unlisted company).
  - A peers CSV; with fewer than 3 peers, comparable companies gets no weight.
  - Green card: "FinValue never fills in a missing value."
  - Amber card: "Planned: upload one annual report PDF per company instead of the workbook."

### 2. Checks & values (`/run/:id/checks`)
- Three stat tiles: "6 / 6 checks passed", "5 · 5 methods with a value (Alpha · Beta)", "0 issues to resolve". Then a green line "✓ All consistency checks passed".
- **Consistency checks** table (columns: check, Alpha Textiles Ltd, Beta Fabrics Ltd, result):
  | Check | Alpha | Beta | Result |
  |---|---|---|---|
  | Same valuation date | 2026-12-31 | 2026-12-31 | ✓ Pass |
  | Same currency and units | INR crore | INR crore | ✓ Pass |
  | Same terminal growth | 5.0% | 5.0% | ✓ Pass |
  | WACC gap within 3 points | 12.0% | 13.0% | ✓ Pass |
  | Same forecast period | 5 years | 5 years | ✓ Pass |
  | WACC above terminal growth | 12.0% > 5.0% | 13.0% > 5.0% | ✓ Pass |
- **Value per share (INR)** table (numbers right-aligned):
  | Method | Alpha | Beta |
  |---|---|---|
  | Market price method (VWAP) | 420.00 | 310.00 |
  | Comparable companies method (EV/EBITDA) | 469.20 | 350.50 |
  | Discounted cash flow method | 592.19 | 371.77 |
  | Earnings capitalisation method | 434.00 | 250.83 |
  | Net asset value method | 220.00 | 190.00 |
- **Market price data** card for each company:
  - Alpha: "90-day VWAP 420.00 (2026-08-28 to 2026-12-31) and 10-day VWAP 420.00. Market price = higher of the two = 420.00 (SEBI ICDR regulation 164 minimum price). Traded 28.8% of shares in 240 trading days: frequently traded."
  - Beta: "90-day VWAP 310.00. Traded 30.0% of shares in 240 trading days: frequently traded."
- A collapsible "Workings: how each value was worked out".
- Buttons: "← New upload" and **Review weights →**.
- Right panel:
  - Green card: "All 6 applicable checks pass. The WACC gap is 1.0 point, within the 3-point limit."
  - Amber card: "Alpha Textiles Ltd: DCF gives the highest value (592.19), NAV the lowest (220.00), a 2.7× spread."
  - Plain card: "Beta Fabrics Ltd: DCF highest (371.77), NAV lowest (190.00), a 2.0× spread."

### 3. Approve weights ◆ (`/run/:id/weights`)
- Heading "Approve method weights", with the lead: FinValue suggests each company's weights from its facts, with the reason under each method. The Registered Valuer sets the final weights; each company's weights must add up to 100%.
- One card with a **2px blue border**, labelled "◆ GATE 1 · REGISTERED VALUER APPROVES THE WEIGHTS AND ASSUMPTIONS". Inside it, for **each company** (Alpha Textiles Ltd, then Beta Fabrics Ltd):
  - The company name with a pill "AI confidence Medium".
  - A table with columns **Method · why this weight** | **Value** | **Suggested** | **Your weight**. The method name is bold, with the reason in small grey text underneath. Your weight is a number input with "%", pre-filled with the suggestion.
  - The last row is **Total**, showing "100% ✓" in green, or e.g. "110% ✗" in red.
  - Suggested weights for both companies: market 30%, comparable companies 30%, DCF 20%, earnings capitalisation 20%, NAV 0%.
  - Reasons (the same for both companies):
    - Market: "Adopted (30%, strong basis): the share is listed and frequently traded, so the price reflects informed buyers and sellers."
    - Comparable companies: "Adopted (30%, strong basis): 5 comparable listed peers and positive EBITDA."
    - DCF: "Adopted (20%, reasonable basis): a 5-year forecast and 3 years of history to test it against."
    - Earnings capitalisation: "Adopted (20%, reasonable basis): 3 years of stable profits."
    - NAV: "Not adopted: the company is a profitable going concern whose assets are used to earn, not to be sold, so earnings and market methods are more relevant."
- Three stat tiles that **update live as the weights change**: "Relative value · Alpha Textiles Ltd" (472.00), "Relative value · Beta Fabrics Ltd" (322.67), and "Ratio at these weights" (**1000 : 1463**, with 0.6836 below).
  - Relative value = sum of (method value × weight).
  - Ratio r = relative value of Beta ÷ relative value of Alpha (shares of Alpha per share of Beta).
  - Show the ratio as `1000 : round(1000 / r)` if r < 1, else `round(r × 1000) : 1000`.
  - If a total isn't 100%, show "—" and "fix the totals".
- Then:
  - An "Approved by" text input.
  - A checkbox: "I approve these weights and the key assumptions (WACC, growth, forecasts, normalisation adjustments)."
  - Buttons "← Checks" and **Approve weights →**.
  - Show errors above the card in a red box, e.g. "Beta Fabrics Ltd: weights add up to 110%; they must add up to 100%", "Enter the name of the person approving", "Tick the box to approve the weights and key assumptions".
  - Approving records the name and time, unlocks steps 4 and 5, and goes to screen 4.
  - Once approved, show a green note "✓ Approved by Riya Shah on 2026-12-16 20:34 · AI suggestion accepted" (or "· weights changed from the AI suggestion"). The valuer can re-approve until sign-off.
- Right panel:
  - "Alpha Textiles Ltd · confidence Medium: Market 30%, CCM 30%, DCF 20%, ECV 20%".
  - The same card for Beta.
  - A "What would change the suggestion" card listing "Give fixed and total assets so FinValue can test whether the company is asset-heavy; if it is, net asset value would carry weight."

### 4. Ratio & fairness (`/run/:id/ratio`)
- Heading "Share exchange ratio", with the lead: at the approved weights, stated the way real schemes state it, with one side fixed at 1000 shares; the valuer chooses the final ratio at sign-off.
- A big card with **1000 : 1463** in about 52px bold. Beside it: "1000 equity shares of **Alpha Textiles Ltd** (₹10 each) for every 1463 equity shares of **Beta Fabrics Ltd** (₹10 each). Fractions are consolidated and sold by a trustee." Below in small grey: "Computed 322.67 / 472.00 = 0.6836 · 1000:1463 = 0.6835".
- A card titled "Range across weight scenarios: 0.6483 to 0.6945":
  - A horizontal range bar with tick marks for each scenario; the approved tick is labelled "▲ approved".
  - A table with columns: weight set | Alpha weights (Market / CCM / DCF / ECV / NAV) | Beta weights | Shares of A per share of B | As 1000 : N:
    - approved (bold row): 30/30/20/20/0, 30/30/20/20/0, 0.6836, 1000 : 1463
    - equal: 25/25/25/25/0 for both, 0.6699, 1000 : 1493
    - market heavy: 50/20/10/20/0 for both, 0.6945, 1000 : 1440
    - dcf heavy: 20/10/50/20/0 for both, 0.6483, 1000 : 1543
- A card titled **AI fairness review**:
  - A green pill on the right: "Fair · confidence High".
  - Grey text: "Supports the Registered Valuer, the Audit Committee and the merchant banker. It is not the statutory fairness opinion, which must come from a SEBI-registered merchant banker. It updates whenever the weights change."
  - A findings table (severity | check and finding). Severity is coloured: Pass green, Minor amber, Major and Fail red. The rows:
    - Pass · **Arithmetic** · "Relative values 322.67 / 472.00 = 0.6836 shares of Alpha Textiles Ltd per share of Beta Fabrics Ltd; every method value is traced to the inputs in the workings."
    - Pass · **Consistent assumptions** · "Same valuation date, currency, growth and forecast period; WACC gap within 3 points."
    - Pass · **Earnings multiples comparable** · "Implied P/E 10.9x (Alpha Textiles Ltd) and 12.9x (Beta Fabrics Ltd)."
  - Support a "Questions for the Registered Valuer" numbered list, shown only when there are questions (none in the sample).
  - Verdict rules for the UI: any Fail → "Not fair" (red); any Major → "Fair with reservations" (amber); otherwise "Fair" (green).
- Buttons: "← Change weights" and **Complete report details →**.
- Right panel:
  - Green card: "Verdict: Fair · confidence High. No major findings."
  - Plain card: "Weighting market heavy raises the ratio to 0.6945; dcf heavy lowers it to 0.6483."

### 5. Details & sign-off ◆ (`/run/:id/signoff`)
- Heading "Report details and sign-off", with the lead: these items can't come from the files; sign-off unlocks when nothing in the report is left to complete.
- A **Rule 8(3) details** card with a pill on the right "7 of 12 Rule 8(3) items covered" (amber) that turns green at 12 of 12. Fields in two columns:
  - Business description · Alpha Textiles Ltd (textarea, pre-filled "Listed textile company that spins and weaves cotton yarn and fabric.")
  - Business description · Beta Fabrics Ltd (textarea, pre-filled "Listed fabric processing company that dyes and finishes fabric.")
  - Appointing authority, Date of appointment, Other experts relied on, Disclosure of interest or conflict, Inspections and investigations.
  - Button "Save details" and the grey text "N item(s) in the report still say [TO COMPLETE]". In the sample, 8 items are still to complete; the count goes to 12 of 12 once every field and the valuer's name and IBBI no. are filled.
- A blue-bordered card "◆ GATE 2 · REGISTERED VALUER SIGNS OFF":
  - Registered Valuer name and IBBI registration no.
  - Final ratio: two number inputs, `[1000] shares of Alpha for every [1463] shares of Beta`.
  - Checkbox "I have reviewed the draft report and sign off this ratio."
  - Buttons "← Ratio" and **Sign off and open report →**.
  - Sign-off is refused, with red errors, if Gate 1 isn't approved, any report item is still to complete, the name or IBBI no. is empty, or the box isn't ticked.
  - After sign-off, the whole run is **locked**: every input is disabled, and the top tag becomes "✓ Signed off · locked".
- Right panel:
  - "Before you sign" (tag "CHECKLIST"), one card per item, green when done and amber when not: "✓ Weights approved by Riya Shah" · "○ 8 report item(s) to complete" · "✓ AI fairness review: Fair" · "○ IBBI registration no. needed".
  - A "Decision log" card: "Inputs loaded · 5 files", "Consistency checks · 6 of 6 passed", "Gate 1 · weights approved by Riya Shah", "Gate 2 · waiting". Below it in small grey: "After sign-off the run is locked. Changing anything needs a new upload."

### 6. Report (`/run/:id/report`)
- Title "Draft report" with an amber pill "Draft · N item(s) to complete". After sign-off: "Final report" with a green pill "✓ Signed off · locked".
- Buttons: "Download workings", "Download inputs", "Download report (.md)", and **Print / save as PDF** (calls window.print). Use print CSS that hides the top bar, stepper and buttons.
- The report sits on a grey "desk" as a white A4-like sheet with a shadow, 860px max width, generous padding. At the top, small grey "Prepared with FinValue". Then:
  - Title "Report on recommendation of fair share exchange ratio", with the subtitle: Proposed amalgamation of Beta Fabrics Ltd ("Transferor Company") into Alpha Textiles Ltd ("Transferee Company").
  - After sign-off, a bold line: "Signed off by Riya Shah (IBBI/RV/…) on 2026-12-16 20:34. Prepared with FinValue; the Registered Valuer is responsible for its contents."
  - A details table: To (the Boards of both companies), Registered Valuer, Appointing authority, Date of appointment, Valuation date, Date of report.
  - Sections:
    - 1 Background, purpose and scope
    - 2 Share capital
    - 3 Sources of information
    - 4 Procedures and valuation standards
    - 5 Valuation approach and methodology (with the reason for each weight per company)
    - 6 Major factors
    - 7 Computation of fair share exchange ratio: a table of approach, method, Alpha value, weight, Beta value, weight; a "Relative value per share" row (472.00 / 322.67); and "Exchange ratio: 1000 : 1463"
    - 8 Recommendation, in a blue left-border box: "1000 (One Thousand) equity shares of Alpha Textiles Ltd of ₹10 each fully paid up for every 1463 (One Thousand Four Hundred Sixty Three) equity shares of Beta Fabrics Ltd of ₹10 each fully paid up."
    - 9 Restrictions on use
    - 10 Caveats, limitations and disclaimers
  - Annexures:
    - 1 Sensitivity to method weights
    - 2 Workings
    - 3 Rule 8(3) checklist
    - 4 Approvals
    - 5 AI weight suggestions
    - 6 AI fairness review (not the statutory fairness opinion)
  - Wherever a detail is missing, show it as a highlighted "[TO COMPLETE]".

## Code structure (so we can connect our Python engine later)
- Put all sample data in `src/data/sample.ts` as typed objects: companies, method values, checks, advice (weights, reasons, confidence, what would change), scenarios, fairness review (verdict, confidence, findings, questions) and report sections.
- Put all data access in `src/services/finvalue.ts`, with async functions that return the sample data for now:
  - `runSample()`
  - `getRun(id)`
  - `approveWeights(id, { by, weightsA, weightsB })`
  - `saveDetails(id, details)`
  - `signOff(id, { by, regNo, finalN, finalD })`
  - These should later call our Python server's endpoints, so keep the screens free of hard-coded numbers.
- Keep the run state (approvals, weights, details, signed off) in React context, persisted in localStorage.
- Use the exact wording above for the labels, gates and disclaimers. Never claim the AI review is a fairness opinion.
