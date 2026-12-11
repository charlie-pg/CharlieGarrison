# Validation and AI use

Development verification ran on December 8, 2026. The application demonstrates a proposed September 30, 2026 allocation using that historical cutoff. It is not a December market update.

## Financial input record

| Input | Value and treatment | Source |
|---|---|---|
| Opening operating data | FY2025 revenue $65,179m, PP&E $24,675m, capex $7,841m, and R&D $13,337m. The operating working-capital lines sum to $48,361m of assets and $33,593m of liabilities, or $14,768m of opening net operating working capital. Cash and debt are excluded from this measure. | [FY2025 Form 10-K, Item 8](https://www.sec.gov/Archives/edgar/data/59478/000005947826000013/lly-20251231.htm) |
| Equity bridge | June 30 cash $8,950m and carrying debt $54,908m ($7,050m current plus $47,858m long term). WACC uses debt fair value of $51,835m ($5,280m commercial paper and $46,555m long-term debt including current portion). All cash is used as a cash proxy. No adjustment for minimum operating cash or other claims is modeled. | [Q2 Form 10-Q, balance sheet and Note 8](https://www.sec.gov/Archives/edgar/data/59478/000005947826000081/lly-20260630.htm) |
| Share bridge | August 3 cover shares of 941.357065m less 50m last disclosed in the employee benefit trust plus 1.3m incremental Q2 EPS shares (893.7m diluted less 892.4m basic), giving 892.657065m. The trust is excluded from EPS. This uses the latest available cover shares, assumes the trust balance persisted, and uses quarter-average incremental dilution as a proxy. It is not an exact September 30 diluted share count. | [Q2 Form 10-Q, cover and p. 5](https://www.sec.gov/Archives/edgar/data/59478/000005947826000081/lly-20260630.htm) · [FY2025 Form 10-K, Employee Benefit Trust](https://www.sec.gov/Archives/edgar/data/59478/000005947826000013/lly-20251231.htm) |
| September 30 NYSE close | $1,157.08 unadjusted for dividends. The displayed historical row was checked December 8 and matched Yahoo's September monthly close after rounding. The close is the comparison price for DCF and the equity capitalization proxy. | [Stock Analysis historical close](https://stockanalysis.com/stocks/lly/history/) · [Yahoo Finance month bars](https://query2.finance.yahoo.com/v8/finance/chart/LLY?period1=1630454400&period2=1790812800&interval=1mo) |
| WACC | Latest DGS10 observation in the September 30 vintage is September 29 at 5.26%. Mature-market ERP of 4.23% is the January 2026 Damodaran estimate carried forward. Beta 1.00 is an illustrative market-beta assumption pending an empirical estimate. Pretax debt cost 5.00% is an assumption within the Q2 note's 4.15%–5.70% issuance range; it is not an observed September market yield. Tax 19.8% carries forward the Project 1 assumption. The app computes cost of equity 9.49%, after-tax debt cost 4.01%, weights 95.22% equity and 4.78% debt, and WACC 9.23%. | [Frozen Treasury vintage](../../data/dgs10-2026-09-30.csv) · [ERP slide](https://pages.stern.nyu.edu/~adamodar/pdfiles/country/val2dayEurope2026.pdf#page=46) · [Q2 Form 10-Q Note 8](https://www.sec.gov/Archives/edgar/data/59478/000005947826000081/lly-20260630.htm) · [Project 1 assumptions](../../LLY_ProForma_Assumptions.md) |
| Forecast cases | Base uses $86bn FY2026 revenue, the August guidance midpoint, then legacy Project 1 growth of 20%, 15%, 12% and 10% and an 83% gross margin. Downside uses the $85bn low end, then reduces annual growth by five percentage points and gross margin to 81%, illustrating pricing and product concentration risk. Years after 2026 and both gross margins are model assumptions. | [August 5 earnings release](https://www.sec.gov/Archives/edgar/data/59478/000005947826000077/q226lillysalesandearningsp.htm) · [Project 1 operating sensitivity](../../lly_proforma.py) |
| Portfolio returns | The bundled Lilly series uses 61 USD monthly dividend-adjusted closes downloaded December 8. The source's start-of-month timestamps were mapped to calendar month-end labels and matched one for one to the 61 Project 2 ETF rows. Both snapshots were retrieved after the cutoff. Monthly returns are simple returns and covariance is annualized by 12. Explicit cash is modeled as zero volatility. | [Lilly snapshot](../data/lly-adjusted-monthly.csv) · [Yahoo Finance month bars](https://query2.finance.yahoo.com/v8/finance/chart/LLY?period1=1630454400&period2=1790812800&interval=1mo) · [Project 2 data record](../../docs/validation-and-ai-use.md) |
| Look-through | Full BIL and VT issuer weights demonstrably available by the cutoff are still missing. Dated quarter-end fund factsheets are useful context but do not provide a complete contemporaneous issuer mapping. Missing weights stay unmapped. | [State Street BIL factsheet](https://www.ssga.com/library-content/products/factsheets/etfs/us/factsheet-us-en-bil.pdf) · [Vanguard VT factsheet](https://workplace.vanguard.com/assets/corp/fund_communications/pdf_publish/us-products/fact-sheet/F3141.pdf) |

Lilly snapshot SHA-256 `51b5c9631b83627aa4dcb445994b1e16f591a099cb694fb78435545d13ba9432`.

## Model reconciliation and limitations

The capstone retains the Project 1 gross-profit, SG&A and R&D mechanics; PP&E roll-forward; FCFF formula; Gordon terminal value; and enterprise-to-equity bridge. It uses a consolidated revenue-scaled working-capital schedule and does not project financing statements. It carries FY2025 capex and R&D as shares of revenue and uses the prior 8.1% beginning PP&E depreciation assumption. Forecast EBIT is a simplified operating measure before separately modeled acquisition, acquired IPR&D and special charges. The DCF excludes separate future deal payments and contingent consideration. Working-capital and capex estimates may misstate reinvestment through a growth transition.

The September valuation discounts the remaining quarter of FY2026 FCFF at 0.25 years and the later full annual flows at 1.25 through 4.25 years. The 2026 stub assumes the final quarter earns one quarter of modeled annual FCFF. No intra-year seasonal model is used. Terminal growth remains 2.5% and terminal FCFF grows directly from the final modeled year. An independent steady-state reinvestment or return-on-capital cross-check remains open.

The saved Project 1 model's $800.13 used 6.9% WACC, FY2025 cash and debt, 893.7m EPS shares and a full first-year discount period. The capstone changes the forecast anchor, working-capital method, timing, WACC and equity bridge. The older standalone $371.59 starts with historical FCFF and compounds a separate FCFF growth path. These prices represent different model specifications. A full line-by-line difference attribution and an independent review of the proxy beta, ERP date, debt yield and share bridge remain open.

## Executed development checks

- Installed the pinned dependencies into a fresh temporary Python 3.14.0 virtual environment. `pip check` reported no broken requirements. This is a developer setup check, with an independent cold run still pending.
- Launched Streamlit 1.67.0 on localhost. The health endpoint returned `ok` and the app page returned HTTP 200. Stopped the development server after the check.
- Ran the 13 capstone tests from the repository root. All passed. Independent fixtures check CAPM and WACC, two years of forecast FCFF, DCF, the stub, portfolio volatility, weighted issuer exposures, and scenario loss. The contradiction fixture gives Lilly 20% upside and 11% aggregated issuer weight. It asserts that the issuer cap fails and the action defers.
- Ran all 12 existing Project 2 tests in the same environment. All passed.
- A separate synthetic integration fixture holds the upside gate fixed and verifies that scenario selection can change the action through the 2% loss limit. The Streamlit test exercised the no-review state and the manual review path. The fixture rationale is test input supplied to the manual path. No generated response was represented as observed evidence.
- Default app output showed $508.31 base and $420.29 downside values, 9.23% WACC, 6.02% starting and 6.48% proposed annualized volatility, and an unfunded demonstration result of **Defer**. Terminal PV was 79.7% of base enterprise value. The app showed 5% known proposed Lilly exposure and 85% unmapped portfolio NAV with no holdings provided. Base upside was −56.1% versus the 15% minimum. These are development reproduction figures for the unchanged demonstration case.

## AI evidence

Codex assisted with source research, implementation, tests and documentation. The live integration sends public summaries to Purdue GenAI Studio only when requested. It uses a fixed HTTPS endpoint, secret environment variables and a request timeout. The returned JSON can select only a computed scenario. The schema, risk/source pairing and downstream financial gates are deterministic. The operator verifies whether the qualitative rationale is supported.

### Live Purdue review — December 8, 2026

Charlie Garrison ran `gemma4:26b-a4b` against the September 30 demonstration. The response arrived at 7:45 p.m. Indianapolis time (December 9, 00:45 UTC). Attempt 1 passed JSON, schema and citation validation with E1 for pricing and E2 for concentration. Charlie reported independently reviewing the SEC sources and accepting the downside scenario. The [original export](evidence/scenario-review.json) preserves the response, accepted review and resulting gates byte for byte. The saved response was re-parsed against the checked-in evidence and matched the accepted review. SHA-256 `55ad9b7e3993108ad4bd5ceda4b45225c7b293fa5b91991fdd90076fe5592d36`.

Charlie observed the Lilly loss contribution gate change from **UNVERIFIED** before acceptance to **FAIL** after acceptance. The export verifies the post-acceptance state. At $420.29 per share, the downside case implied a 3.18% portfolio loss from the known direct Lilly position alone, above the 2.00% limit. The 57.31% upper bound treats all unmapped NAV as Lilly for bounding purposes. The proposed issuer check remained **UNVERIFIED**, and the demonstration action remained **Defer**.

The user previously reported a live reply with evidence descriptions in place of IDs. That reply was rejected. The development correction added explicit IDs and an example to the prompt, constrained the request with Purdue’s structured output schema, and allowed one citation-only retry. The earlier raw reply is absent from this export. The preserved run succeeded on the first attempt. No manual correction was entered for the accepted response. The tests reproduce the description-instead-of-ID failure with a synthetic fixture and verify that the retry preserves both replies.

All 20 capstone tests passed after the TLS, parser and citation changes, including Streamlit tests for the manual review and Purdue retry flows. The live run above supplies authenticated evidence separately from those tests. The demonstration output is separate from the final investment committee recommendation and the approve/revise/defer/reject system-use assessment.
## Locked Changed-Input Record
December 9th, 2026 4:40PM EST
c736235
Maximum Lilly loss contibution changes from 2% to 4%
Increasing the risk limit allows for a portfolio to have more room or take on riskier investments, which results in an increase in estimated potential loss. However, for a fixed risk limit. The higher the estimated potential loss is, the closer that portfolio is to exceeding the risk limit.
The risk gate status will fail if the potential loss exceeds the risk limit. And even if the potential loss is higher as long as it stays within the risk limit then it will pass the risk rule.
I think changing the risk limit could change the overall recommendation. The overall recommendation will be to defer if the risk rule fails when the potential loss exceeds the risk limit.
After changing the risk limit from 2% to 4%, I expect the risk gate to pass because the estimated minimum Lilly-specific portfolio loss is 3.18%, which exceeds 2% but is within 4%.
I expect the overall investment recommendation to change from defer to buy because the new risk gate of 4% passes and there is more room to invest in a riskier stock like Lilly.
Proposed Lilly allocation: 5%
- Minimum valuation upside: 15%
- Minimum cash allocation: 5%
- Maximum single-company exposure: 10%
- Maximum portfolio volatility: 15%
- Selected scenario: Downside
- Issuer holdings uploaded: None
- Same manual review and rationale in both runs

## Locked Experiment Results

I don't think the numerical loss contribution changed. The risk gate status changed because, at the baseline risk limit of 2%, the Lilly scenario loss contribution said FAIL, while at the 4% risk limit, it said UNVERIFIED. The overall recommendation to Defer stayed the same. These results did not match my predictions because I thought the 4% risk limit would change the risk gate status to PASS and change the overall recommendation to Buy, neither of which occurred.
I think the risk gate status became unverified because the application states that the evidence review is incomplete. Therefore, it cannot fully verify whether the investment meets the risk limit. I also believe that the overall recommendation remained Defer because there were unresolved problems in the portfolio, such as the single-company exposure being unverified and the base valuation upside being below the minimum. While the risk limit increased, it still wasn't enough to change the overall investment recommendation because other areas remained unresolved.

### Evidence and reconciliation

Charlie Garrison operated Streamlit on December 9, 2026, using the September 30 demonstration and the same manual Downside review citing E2 in both runs. Both exports record Manual review mode and an empty Purdue attempt history. The app revision was `c736235`. The [prediction commit](https://github.com/charlie-pg/CharlieGarrison/commit/41143f4be01001f688c1967f80c0917f33d6bcbd) is timestamped December 9, 2026 at 4:41:11 p.m. EST. Charlie reported pushing it to GitHub before execution.

| Recorded output | Baseline | Changed input |
|---|---:|---:|
| Maximum Lilly portfolio loss contribution | 2.00% | 4.00% |
| Selected downside value | $420.29 per share | $420.29 per share |
| Proposed Lilly loss contribution bounds | 3.18%–57.31% of NAV | 3.18%–57.31% of NAV |
| Proposed Lilly loss gate | **FAIL** | **UNVERIFIED** |
| Single-company exposure | **UNVERIFIED** | **UNVERIFIED** |
| Base valuation upside vs. minimum | −56.1% vs. +15.0% | −56.1% vs. +15.0% |
| Demonstration action | **Defer** | **Defer** |

The JSON exports differ only in the entered limit and resulting Lilly loss status. Changing the policy threshold leaves the valuation and exposure inputs fixed, so the numerical bounds are identical. At 2.00% the known direct-position loss exceeds the limit. At 4.00% the known loss is below the limit, but the upper bound exceeds it because 85% of proposed NAV lacks issuer look-through. The 57.31% figure is a conservative bound that assigns all unmapped NAV to Lilly. The gate became **UNVERIFIED**, while the prediction expected **PASS**. Incomplete portfolio evidence, unverified single-company exposure and insufficient base valuation upside kept the action at **Defer**. The prediction expected **Buy**.

- [Manual Downside review screenshot](evidence/manual-review.png)
- [2% baseline screenshot](evidence/baseline-2pct.png) and [original JSON](evidence/manual-baseline-2pct.json)
- [4% changed-input screenshot](evidence/changed-4pct.png) and [original JSON](evidence/manual-changed-4pct.json)

### AI assistance disclosure

ChatGPT helped clarify the assignment instructions, baseline figures and experiment setup, including the input to change. Charlie wrote his own locked prediction and observations and operated the application using the same manual review in both runs. After the run, ChatGPT helped interpret the results, clarify the grammar and wording of the supporting documentation, and check the preserved evidence against the application logic. The original prediction and Charlie's observation paragraphs above are retained verbatim.

## Independent cold-run status

As of December 10, 2026, the independent cold run is incomplete. The fresh developer installation, automated tests, and local launch documented above establish developer-side reproducibility. No independent reviewer record or cold-run output was available for the submission package.
