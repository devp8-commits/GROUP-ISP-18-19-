# Presentation Script by Member
**Deck:** India_MA_Valuation_Agent_Concise.pdf (13 slides)
**Team:** Dev Patel, Krish Patel, Dakshil Shah, Daksh Patel

## Slide split

13 slides across 4 people cannot divide evenly, so the first member takes one extra slide. Each block is a single topic, so the hand-offs are clean.

| Member | Slides | Count | Topic |
|---|---|---|---|
| Dev Patel | 1–4 | 4 | Intro, problem, who feels the pain, competitors |
| Krish Patel | 5–7 | 3 | Who pays, why now, our product |
| Dakshil Shah | 8–10 | 3 | The agents, why separate agents, what we built |
| Daksh Patel | 11–13 | 3 | Risk and week one, next steps, sources |

Estimated total: about 7–8 minutes.

---

## Dev Patel (Slides 1–4)

**Slide 1: Title** (about 30 seconds)
"Hi, we are the finance agentic AI team. Our project is a swap-ratio valuation agent for Indian mergers. The idea in one line: AI agents draft the valuation, and a registered valuer reviews it and signs. The AI never signs. Krish, Dakshil and Daksh will take you through the rest, and I will start with the problem."

**Slide 2: The problem** (about 75 seconds)
"Valuations get challenged, and mergers take months. In the Philips India case, two DCF valuations of the same company came out at Rs 740 per share on one side and Rs 4,605 to Rs 6,119 on the other. That case went to NCLT in 2024. On timing, the HDFC merger was expected to take 15 to 18 months, based on a 2022 estimate. And M&A activity is growing: India recorded 963 deals in 2025, up 41% on 2024."

**Slide 3: Who has the pain** (about 75 seconds)
"Four groups feel this. Registered valuers: there are about 468 on one IBBI list, and a report costs Rs 25,000 or more, taking 4 to 5 days according to one vendor. Merchant bankers: a report costs Rs 65,000 or more, about 8 days per a vendor. Companies in schemes: 15 to 18 months for HDFC, which is one case. Minority shareholders: the Philips case went to NCLT and then NCLAT. The main point is that the cost is delay, not fees. We should also be clear that we did not find how often this happens. If someone asks, we say so."

**Slide 4: Who else solves it** (about 75 seconds)
"Some tools already exist. FinLensy in India makes AI valuation reports, but has no merger or swap-ratio flow. Enterslice is an Indian valuation services firm, not software. Valutico, from Europe, does DCF, LBO and multiples, but has no Indian rules and no swap ratio. Equidam, also European, uses five valuation methods, has no merger flow, and costs $398 as a one-time payment. Our gap is that no tool does the swap ratio with IBBI sign-off. This comes from reading their websites. We have not tested them."

---

## Krish Patel (Slides 5–7)

**Slide 5: Who would pay** (about 60 seconds)
"Our buyer is the registered valuer firm. They sign the reports, carry the liability, and handle many reports. Today a report costs Rs 25,000 to Rs 75,000, based on vendor quotes. Our first estimate is a few thousand rupees per report, or a seat plan in the low lakhs per year. To be clear, that estimate is not sourced. We plan to test it with at least five valuers before we set a price."

**Slide 6: Why now** (about 75 seconds)
"Valuer rules are already in force, and more may follow. First, only IBBI-registered valuers can sign valuation reports under Section 247 of the Companies Act. That is in force. Second, SEBI guidance from November 2026 says merchant bankers doing valuation need IBBI registration. That is one applicant's guidance, not a rule. Third, fast-track mergers from September 2025 widened eligibility. That source is secondary, so we will check the notification. Fourth, the Corporate Laws Bill 2026 would cut scheme approval from 90% to 75%. It is a bill, not law, so we present it as a possibility."

**Slide 7: Our product** (about 75 seconds)
"Our product has four steps, and a valuer approves at three points. Step 1 is Intake, an AI agent that reads the company files. Step 2 is a code check that confirms both companies are on the same basis. Step 3 is the valuation, run by a code agent. Step 4 is drafting, by an AI agent. Then a registered valuer signs. The valuer sets the weights, which is H1. The valuer clears the flags, which is H2. The valuer signs, which is H3. If a step fails, the run stops and explains why. No partial report is written."

---

## Dakshil Shah (Slides 8–10)

**Slide 8: The agents** (about 90 seconds)
"Here are our four agents, each with one job and a clear hand-off. Agent 1, Intake, reads the filings and price files, and tags every number with its source. Agent 2, the consistency check, is a code check. It confirms both companies use the same date, price window, currency and share basis. Agent 3, Valuation, is a code agent. It runs the methods and the swap ratio, and builds the sensitivity table. It runs only after a pass from the check. Agent 4, Drafting, is an AI agent. It writes the draft report, and every number cites its source. The valuer owns the weights, the flags and the signature. No agent signs, picks weights, or sends anything out."

**Slide 9: Why separate agents** (about 75 seconds)
"Why not one agent? Four reasons. Each step can be tested alone. A bad file stops at intake, before any number exists. The drafting step cannot change a figure. And with one agent, a wrong number cannot be traced to its cause. The table on the right shows what happens when each step fails. Intake stops on missing data or bad dates. The check lets the valuer decide when inputs do not match. Valuation stops when the weights do not total 100%. Drafting is blocked if a figure is not in the results. The valuer rejects or edits if there is any doubt."

**Slide 10: What we built** (about 75 seconds)
"We have built the calculator, and it works on made-up data. At 50/50 weights, the swap ratio is 0.3505. Across all weight splits, it ranges from 0.326 to 0.383. All 23 unit tests pass. The market value per share for the two companies is 1,032 and 336. To be clear, the ratio means new Acquirer shares for each one Target share. This is made-up data, not a valuation. Every figure in the report names its source line in the input file."

---

## Daksh Patel (Slides 11–13)

**Slide 11: Risk and week one** (about 75 seconds)
"Our biggest risk is trust. The riskiest assumption is that valuers will sign an AI-assisted draft, and that the NCLT will accept it. The main way it fails is if a valuer signs a wrong figure. To reduce that, every figure is traced, and a signature always stays required. For week one, we plan two things. First, interview five valuers about their tools, hours and fees. Second, rebuild one public past swap-ratio report, with a valuer checking each step."

**Slide 12: Next steps** (about 60 seconds)
"Before we build a pilot, we have five checks. One, count valuers on the IBBI register for merger work. Two, count schemes filed in 2025 and 2026. Three, interview 5 to 10 valuers and merchant bankers. Four, read the primary texts: the valuer capital rule and the SEBI letter. Five, pilot one report with a valuer checking every step. We have a go or no-go after steps 1 to 3. We build only if the valuer count and interviews support it."

**Slide 13: Sources** (about 45 seconds)
"Here is where our numbers come from: the Philips case, the HDFC timeline, the 2025 deal count, the IBBI valuer list and framework, vendor fee quotes, the SEBI guidance, the Corporate Laws Bill, and the four competitor websites. Before we present, every link must be opened and checked. Thank you. We are happy to take questions."

---

## Likely questions and answers

- **How often does this happen?** We did not find that in our research. Say so.
- **Are the fee numbers reliable?** They come from vendor websites, so they are vendor quotes. Our own estimate is unsourced until we test it with valuers.
- **Is the calculator a real valuation?** No. It runs on made-up data and is a proof of concept.
- **Will the NCLT accept an AI-assisted report?** That is our riskiest assumption, and it is open.
