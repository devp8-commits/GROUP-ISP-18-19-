# Presentation script: India_MA_Valuation_Agent_Concise.pptx

About 8 minutes in total. Each speaker says the lines in the "Say" blocks in their own words. Read the "If asked" answers before Monday.

## Who speaks

| Speaker | Slides | Why |
|---|---|---|
| **Daksh Patel** | 1 | The easiest slide: title and team introduction |
| **Dev Patel** | 2, 3, 4, 5 | The problem, who has it, competitors, who pays |
| **Krish Patel** | 6, 7, 8, 9 | Why now, how the product works, the agents, why separate agents |
| **Dakshil Shah** | 10, 11, 12, 13 | What we built, risk, next steps, sources |

Every member must still be able to answer questions on any slide.

---

## Slide 1 · Daksh Patel (about 30 seconds)

**Say:** "Good morning. We are Dev, Krish, Dakshil and me, Daksh. Our project is a swap-ratio valuation agent for Indian mergers. In one line: AI agents draft the valuation, and a registered valuer reviews and signs it. Dev will start with the problem."

**If asked "Why a swap ratio?"**
In a share-swap merger, the target's shareholders receive acquirer shares. The swap ratio says how many. It is the number that gets challenged.

---

## Slide 2 · Dev Patel (about 45 seconds)

**Say:** "Here is why this matters. In the Philips India case, two valuers both used a DCF, and got Rs 740 and Rs 4,605 to Rs 6,119 per share. The gap is about six to eight times. The HDFC merger was expected to take 15 to 18 months. And India had 963 M&A deals in 2025, up 41%."

**If asked "How do you know these numbers?"**
Philips: outlookbusiness.com. HDFC timeline: business-standard.com, a 2022 estimate, so it is not a final outcome. Deal count: Grant Thornton's 2025 deal tracker. All three are on the sources slide. Check each link before presenting.

**If asked "Is this a fee problem?"**
No. The fees are small. The cost is delay, rework and disputes.

---

## Slide 3 · Dev Patel (about 45 seconds)

**Say:** "Four groups carry this pain. Registered valuers, with about 468 on one IBBI list. Merchant bankers. Companies in schemes, where the wait is 15 to 18 months. And minority shareholders, who went to NCLT and NCLAT in the Philips case. The bottom line says what we could not find: how often this happens."

**If asked "How often does it happen?"**
We did not find a count of valuers' swap-ratio jobs or of schemes per year. We are counting schemes in the next steps.

**If asked "Where does the 468 come from?"**
The IBBI service-provider list for registered valuers, filtered by the RVO list. It is a count of one list, not the national total.

---

## Slide 4 · Dev Patel (about 40 seconds)

**Say:** "Four tools come close. FinLensy and Enterslice are Indian. Valutico and Equidam are European. Each does valuation, but none does the swap ratio, and none has an IBBI sign-off flow. This comes from reading their websites, not from testing them."

**If asked "Did you test them?"**
No. We read their websites. We say so on the slide. A demo is in the next steps.

**If asked "Is ValueEQ a competitor?"**
We could not verify ValueEQ, so it is not on the slide.

---

## Slide 5 · Dev Patel (about 40 seconds)

**Say:** "The buyers are registered valuer firms. They sign reports and carry the liability. Vendors quote Rs 25,000 to 75,000 per report. Our first estimate is a few thousand rupees per report, or a seat plan. That is not sourced. We will test it with five or more valuers before setting a price."

**If asked "Who else pays?"**
Merchant banks and law or CA firms. We did not find a budget figure for them, so we did not put a number on it.

---

## Slide 6 · Krish Patel (about 40 seconds)

**Say:** "Why now? Only IBBI-registered valuers can sign valuation reports, under Section 247. That is in force. SEBI's November 2026 guidance says merchant bankers doing valuation need registration, but that came from one applicant, so it is guidance, not a rule. The fast-track merger rules are from September 2025. And the Corporate Laws Bill would cut the approval threshold from 90% to 75%. That would reduce objections, so it weakens our case. We say that openly."

**If asked "Does the Bill weaken your idea?"**
Yes, possibly. Fewer objections mean less need for a stronger swap-ratio report. We show this as a risk.

---

## Slide 7 · Krish Patel (about 45 seconds)

**Say:** "This is the product in four steps. The company files go to an intake agent, which is AI. A consistency check, which is code, confirms both companies use the same assumptions. A valuation agent, which is code, does all the arithmetic. A drafting agent, which is AI, writes the report. The valuer approves at three points: setting the weights, clearing flags, and signing. The AI never signs, never chooses the weights, and never sends anything out."

**If asked "Which parts are AI?"**
Intake and drafting use an AI model. Valuation and the consistency check are code. The model never does arithmetic.

**If asked "What does 'H1, H2, H3' mean?"**
H1: the valuer sets the weights. H2: the valuer clears each flag. H3: the valuer signs.

---

## Slide 8 · Krish Patel (about 60 seconds)

**Say:** "Here are the four agents, each with one job. Intake is an AI agent. It reads the filings and tags every number with its source. Next is the consistency check, which is code. It confirms both companies use the same date, window, currency and share basis, and passes only a clean pack on. Valuation is a code agent. It runs the methods and the swap ratio. Drafting is an AI agent. It writes the report, and every number cites its source. Each arrow is a hand-off with a named input and output. The valuer is the last step."

**If asked "Why is valuation code, not AI?"**
Arithmetic must be exact and repeatable. A model can make a small error without showing it. The calculator has 23 tests.

**If asked "Can the drafting agent change a number?"**
No. It may only use numbers from the valuation results. Any other number is blocked.

---

## Slide 9 · Krish Patel (about 40 seconds)

**Say:** "Why separate agents? Each step can be tested alone. A bad file stops at intake, before any number exists. The drafting step cannot change a figure. With one agent, a wrong number cannot be traced to its cause. And if a step fails, the run stops and says why."

**If asked "What if the drafting agent makes up a number?"**
The rule is that every number must come from the results. A number not in the results is blocked and flagged, and the valuer still signs.

**If asked "What if the valuation is wrong?"**
The calculator has 23 unit tests. A weight split that does not add to 100% stops the run.

---

## Slide 10 · Dakshil Shah (about 40 seconds)

**Say:** "This is what we have built. A calculator for the market-price and NAV methods. On made-up data, it gives a swap ratio of 0.3505 at 50/50 weights, and between 0.326 and 0.383 across all weight splits. The 23 tests pass. Every figure names its source line."

**If asked "Is this a real valuation?"**
No. The data is made up. It is a draft tool for a valuer to review.

**If asked "What does 0.3505 mean?"**
About 0.35 new Acquirer share for each 1 Target share, on made-up figures.

---

## Slide 11 · Dakshil Shah (about 40 seconds)

**Say:** "Our riskiest assumption is trust: that valuers will sign an AI-assisted draft, and that the NCLT will accept it. We have not tested either. The main way it fails is a valuer signing a wrong figure. Every figure is traced, and a signature is always required. In week one we interview five valuers, and rebuild one public past report with a valuer checking each step."

**If asked "Do you know the IBBI rules on AI?"**
No. We have not checked them. It is in the next steps.

---

## Slide 12 · Dakshil Shah (about 30 seconds)

**Say:** "Before we build a pilot, five checks. Count the valuers, count the schemes, interview five to ten valuers and merchant bankers, read the primary texts, and pilot one report. We go or no-go after the first three."

**If asked "What is the go or no-go rule?"**
We build a pilot only if the valuer count and the interviews support it.

---

## Slide 13 · Dakshil Shah (about 20 seconds)

**Say:** "All our sources are on this slide, and we are ready to show any of them."

**Before presenting, open every link yourself and only then say you checked them.** Nobody on the team has checked them yet. If a link fails, drop the number that depends on it.

---

## Rules for the four of us

- Do not cite the Hyderabad NCLT 1:413 challenge. It failed verification.
- Do not mention the Bansi Mehta & Co and Deloitte valuers. We could not confirm them.
- If you don't know an answer, say so: "We did not find that. We will check."
