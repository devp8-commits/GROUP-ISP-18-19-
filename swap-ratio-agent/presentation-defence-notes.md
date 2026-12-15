# Defence notes: deck v2 (India_MA_Valuation_Agent_Research_v2.pptx)

Every group member should be able to answer each question below. Figures come from the deck's own source lines. They were recorded as checked in the deck, but **re-open each link yourself before Monday**.

## Guideline checklist: where each point is in the deck

| Guideline | Slide(s) | Status |
|---|---|---|
| At least 3 agents, one job each | 3, 4 | Done: intake, consistency check, valuation, drafting |
| What each receives, produces, passes on | 4, 5 | Done: flow diagram on slide 5 |
| Where a human approves or overrides | 5 | Done: gates H1 (weights), H2 (flags), H3 (sign-off) |
| Where agents must never act | 5 | Done: signing, weights, filings, sending, overwriting |
| Why separate agents; what if one fails | 6 | Done |
| Is the pain real, with numbers | 8, 9, 10 | From the earlier deck |
| Who else solves it | 11, 12 | From the earlier deck |
| Who would pay, amount, budget | 13, 14 | From the earlier deck; estimate only |
| Why now | 15, 16 | From the earlier deck |
| Riskiest assumption, failure, week one | 17 | Done |
| Sources for every figure | 19 | Re-check every link yourself |

## Questions to be ready for

**Why separate agents rather than one?**
Each stage can be tested alone. A bad input stops at intake, before any number exists. The drafting step cannot change a figure. With one agent, a wrong number cannot be traced to the step that caused it.

**What happens if one agent is wrong or fails?**
Intake, valuation: the run stops, names the reason, writes no report. Consistency: the valuer decides. Drafting: a figure not in the results is blocked. The valuer always signs, so the final check is human.

**Who decides the weights and the ratio?**
The valuer types the weights (gate H1). The agents only calculate and show the effect of each split in the sensitivity table. The agents never pick a weight or the final ratio.

**How many agents are there, and which ones are AI?**
Four steps, with three agents at minimum as the guideline requires. Two are AI agents: intake (reads filings) and drafting (writes the report). One is a code agent: valuation (runs the arithmetic). One is a code check: consistency (confirms the two companies' inputs match). Say that the AI never does the arithmetic, and that the valuation and consistency steps are not AI.

**Is the agent calculating the numbers, or is the AI?**
Code does every calculation. The model writes words, not figures. The calculator in our repo has 23 unit tests. It is built for market price and NAV only, so far.

**Is the pain real?**
Use these figures, and say where each comes from: 963 Indian M&A deals in 2025, up 41% (Grant Thornton); a 6–8x gap between two DCF values in the Philips India case (Rs 740 against Rs 4,605–6,119; outlookbusiness.com); about 15–18 months expected for the HDFC merger (Business Standard, 2022 estimate). The fee is small; the cost is delay and disputes.

**Who has the problem?**
Registered valuers (about 468 on one RVO list; national total not found), merchant bankers, companies in schemes, minority shareholders. Only the valuers' numbers are partly sourced. Say so.

**Who else solves it, and what do they miss?**
FinLensy, Enterslice, Valutico, Equidam, ValueEQ. None found covering the Indian swap-ratio flow with IBBI sign-off. This is a reading of competitor websites, not a feature test. Say so.

**Who would pay, how much, from which budget?**
Registered valuer firms: report fees of about Rs 25,000–75,000 per report (vendor quotes). This is an estimate. Test it with five or more valuers before setting a price.

**Why now?**
Section 247 valuer registration (in force). SEBI's November 2026 informal guidance (one applicant, not a regulation). Fast-track merger rules of September 2025 (secondary source). The Corporate Laws (Amendment) Bill 2026 would cut approval thresholds from 90% to 75%, which would weaken the urgency case. Say that this risk exists.

**What is your riskiest assumption?**
That valuers will check and sign an AI-assisted draft, and that the NCLT will accept it. Not tested. The IBBI rules on AI-assisted reports are not checked.

**What is the main way the product fails?**
A tired valuer signs a wrong figure. Mitigation: traced figures, the untraced-number block, and a required signature.

**What do you build in week one?**
Interview five valuers. Rebuild one public past swap-ratio report from its published figures, with a valuer checking each step. The calculator already exists.

## Figures to re-check yourself (each needs its link opened)

| Figure | Where | Source named in deck | Checked by |
|---|---|---|---|
| 963 deals, up 41% | slide 8 | grantthornton.in annual dealtracker 2025 | |
| Rs 740 vs Rs 4,605–6,119 | slides 8, 10 | outlookbusiness.com (Philips) | |
| 15–18 months (HDFC) | slide 8, 9 | business-standard.com (HDFC, 2022) | |
| 42:25 HDFC ratio | slide 7 | icicidirect.com HDFC blog | |
| Bansi Mehta & Co and Deloitte as valuers | slide 7 | not named in the deck's source list | **not verified; drop if you can't confirm** |
| About 468 valuers on RVO list | slide 9 | ibbi.gov.in service-provider list | |
| Rs 25,000 and Rs 65,000 report fees | slides 9, 14 | ezylegal.in pricing (vendor) | |
| Rs 1.5 lakh transaction cost | slide 13 | echai.ventures (vendor) | |
| 45% practitioners using AI | slide 16 | YourStory, citing Bain (second-hand) | |
| Rs 2.6M raised by GrowthPal | slide 16 | inc42.com | |
| Section 230(4): 10% to object | slide 10 | statute | |
| Corporate Laws Bill: 90% to 75% | slide 15 | mondaq.com | |

## Rules for the presentation

- Do not cite the Hyderabad NCLT 1:413 challenge (the deck says it failed verification).
- Every number on a slide must match its source line. If you can't open a link, drop the number.
