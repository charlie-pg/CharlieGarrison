# Lilly allocation and system decision

I used ChatGPT to clarify experiment instructions and help interpret and edit the results. Codex assisted with source research, implementation, validation and drafting. Purdue GenAI Studio’s `gemma4:26b-a4b` assessed qualitative evidence and suggested an operating scenario.

I own the analysis and decisions. This project is for education and does not provide investment advice.

## Committee action

- **Investment action · Defer the proposed Lilly purchase.** Keep the demonstration portfolio at 50% BIL, 40% VT and 10% cash. The proposal would move 5 percentage points from BIL into Lilly. The September 30, 2026 record shows insufficient valuation upside, an unverified issuer cap and a failed downside budget at the original 2% limit.
- **System decision · Revise before decision use.** Use the system to compare scenarios and explain blocked trades in a paper review.

**Committee ask.** Keep the current allocation and defer the proposed 5% Lilly purchase. Authorize paper review and revision of the system. Bring both decisions back to the committee after verifying dated issuer holdings and reviewing the valuation inputs and independent cold-run results. Withhold funded use and reconsider the trade only if it clears the approved valuation and portfolio limits.

## Evidence

The September 30 close was **$1,157.08**. The modeled downside-to-base range was **$420.29–$508.31**, with **−56.1%** base upside versus the provisional **+15%** requirement. The proposed trade raised estimated volatility from **6.02% to 6.48%**, below the **15% analyst threshold**. Explicit cash stayed at **10%**, above the **5% floor**. The **10% issuer cap** could not be verified. The purchased 5% Lilly position was known, but 85% of proposed NAV was unmapped for issuer exposure. [Sources and valuation checks](validation-and-ai-use.md)

The live Purdue review cited pricing and concentration. I checked the cited SEC evidence and accepted Downside. The resulting modeled Lilly loss was at least **3.18% of portfolio NAV**, above the **2% provisional limit**. The locked experiment raised that limit to **4%**, holding the scenario and exposure fixed. The loss gate moved from **Fail** to **Unverified** because the 4% limit lay inside the unchanged loss bounds. The action stayed **Defer**. A separate synthetic contradiction test blocked a trade with 20% upside when combined issuer exposure reached 11%. [Live evidence](evidence/scenario-review.json) · [Locked experiment and tests](validation-and-ai-use.md#locked-experiment-results)

## Conditions for reconsideration

Reopen the purchase if a dated refresh meets the approved valuation and downside thresholds and demonstrates compliance with the cash, issuer and volatility gates. Monitor realized pricing and concentration in key products, capex and cash conversion, portfolio weight drift, and the timeliness and coverage of issuer data. A failed check or missing coverage warrants a fresh review before funding.

Reconsider the system for decision use once fund holdings establish direct and indirect issuer exposure, an independent user reproduces the output from a clean checkout, and a reviewer checks the beta, debt yield, equity risk premium, share dilution, and steady-state reinvestment assumptions. The base model derives **79.7% of enterprise value** from terminal value. A confirmed change to a material input should prompt a rerun and review of the decision. The scenario loss range is a conditional bound. The model cannot establish future returns, an exact valuation-date diluted share count, or the precise loss while indirect exposure remains incomplete.
