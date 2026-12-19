# Session 1 ideas

## Idea 1: Chargeback evidence agent

**Target user:** disputes / risk executive at an Indian e-commerce or D2C merchant

**Pain today:** each chargeback needs evidence from orders, delivery proof, customer chats and refund records, spread across different tools. Deadlines are short (often about 7 days), so many disputes are accepted by default and the money is lost.

**What the agent does:** reads the dispute notice and its reason code, pulls the matching order, delivery and chat records, judges whether the dispute is winnable, and drafts the representment response with the evidence attached.

**What a human must still decide:** whether to contest or accept each dispute, and sign off the final response before it goes to the gateway.

**Data:** made-up dispute notices, order records, delivery logs and customer chats.

**Competition:** gateways (Razorpay, Adyen/BillDesk) give a dispute dashboard and global tools automate chargebacks, but nobody yet clearly offers an agent that assembles evidence across an Indian merchant's own systems and drafts the response (to verify).

## Idea 2: M&A due-diligence red-flag agent

**Target user:** analyst on a mid-market M&A or PE deal team in India

**Pain today:** red flags (cap table not matching MCA filings, missing allotment filings, GST mismatches, related-party transactions, unregistered charges) are spread across the data room and are often found late, which reprices or kills deals.

**What the agent does:** reads a mock data room (financials, MCA filings, GST returns, key contracts), cross-checks the documents against each other, and lists each red flag with its source and a severity.

**What a human must still decide:** which flags matter, whether to go ahead, and how to reflect them in price, indemnities or closing conditions.

**Data:** a made-up target company data room.

**Competition:** law firms and Big 4 use AI internally and ICAI lists a due-diligence report use case, but nobody yet clearly sells a red-flag agent built for Indian MCA/GST filings to mid-market deal teams (to verify).

## Idea 3 (backup): Settlement reconciliation agent

**Target user:** reconciliation analyst at a payment aggregator or large merchant

**Pain today:** UPI and card settlement files do not match gateway reports and the ledger, and the breaks are cleared by hand days later.

**What the agent does:** matches the three sources, explains each break, and drafts the dispute ticket to the bank.

**What a human must still decide:** write-offs and escalation to the bank.

**Data:** made-up settlement files and ledger entries.

**Competition:** crowded. Razorpay Recon, Recko, OneCap and Cashfree already offer AI reconciliation, so this is our weakest idea.

## Idea 4: Swap-ratio valuation agent (M&A)

**Target user:** analyst at a registered valuer, merchant banker or company finance team working on an Indian merger or amalgamation

**Pain today:** in a share-swap merger, valuers must value both companies with several methods (market price, comparables, DCF, net asset value), weight them and recommend a fair share exchange ratio. Building the models and the report takes weeks, and input errors or inconsistent assumptions can upset shareholders and draw objections at NCLT.

**What the agent does:** reads both companies' financials and share price history, runs each valuation method, shows how different weightings change the swap ratio, checks that both valuations use consistent assumptions, and drafts the share exchange ratio report with every number traced to its source.

**What a human must still decide:** the method weights, key assumptions and the final ratio, which the registered valuer signs and the boards approve.

**Data:** made-up financials and share prices for two companies for the demo; for the pilot, public listed-company data (BSE/NSE filings, annual reports, price history) plus public swap-ratio reports from past Indian mergers as format examples.

**Decisions so far:**
- Positioning: the agent drafts the report and workings; a registered valuer reviews, owns and signs it (Companies Act Section 247).
- Weights: the agent runs consistency checks on assumptions and shows a sensitivity range for the swap ratio; the human chooses the weights.
- First buyer: boutique registered valuer firms.
- Next step: interview five valuers to test whether the pain and the market gap are real before building.

**Competition:** swap ratios are prepared by registered valuers and Big 4 firms, often with a separate fairness opinion. Nobody yet clearly offers an agent that builds the multi-method valuation and drafts the report for smaller valuers (to verify).

## Final choice

Idea 4 (swap-ratio valuation agent) is our final project idea.

Earlier favourite: Idea 2 (M&A red flags): the pain is costly, the documents are messy, and a human clearly keeps the final call. Idea 4 was a strong alternative in the same M&A space.
