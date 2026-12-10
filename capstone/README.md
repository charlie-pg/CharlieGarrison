# Lilly allocation review

I used ChatGPT to clarify project and experiment requirements, discuss the baseline and results, and help edit the written materials. Codex assisted with source research, implementation, testing, and drafting. The application uses Purdue GenAI Studio’s `gemma4:26b-a4b` to interpret qualitative evidence and suggest a scenario.

I own the analysis and decisions. This project is for education and does not provide investment advice.

The Streamlit app helps a lead analyst brief an investment committee on a historical September 30, 2026 trade. The starting portfolio is 50% BIL, 40% VT and 10% explicit cash. The proposed trade shifts five percentage points from BIL to direct Lilly stock. The application reports the modeled investment action; the final committee and system-use recommendations are separate deliverables.

## Run locally

Use Python 3.14.0 and run from the repository root on macOS or Linux.

```sh
python3 -m venv capstone/.venv
source capstone/.venv/bin/activate
python -m pip install -r capstone/requirements.txt
python -B -m unittest discover -s capstone -p 'test_*.py' -v
python -B -m streamlit run capstone/app.py --server.address 127.0.0.1
```

Open the URL printed by Streamlit. After installation, the default case and manual review run offline. No holdings upload is required to see the evidence gaps. From GitHub, clone the whole repository and open this README from `capstone/` while running commands from the repository root. This app imports portfolio math and Project 2's price, benchmark and signal functions, and reads the frozen ETF and Treasury data at the repository root.

## Review the scenario

To use Purdue, create an API key in Purdue GenAI Studio and set `GENAI_API_KEY` securely in your shell environment. Set `GENAI_MODEL` to a hosted model ID enabled for your account. For example, in macOS zsh use `read -rs 'GENAI_API_KEY?Purdue key: '` and then `export GENAI_API_KEY`. Keep the key out of files, command arguments and version control. The app sends only the public evidence summaries and scenario definitions to the documented Purdue HTTPS endpoint. [Purdue API guide](https://docs.rcac.purdue.edu/services/genai/api/)

Open **Scenario review**, request a Purdue review and inspect the response and cited sources. The scenario affects the portfolio only after deterministic validation and user confirmation. If the API is unavailable, or if review requires correction, select **Manual review**, choose a scenario and evidence, and explain how the risks affect it. If Purdue produced an original response, document why you rejected or corrected it. Download the audit record with the accepted input and decision effect. Use **No review** to leave the assessment unverified.

## Issuer holdings

Upload a JSON object with a BIL and/or VT entry. Each entry needs `holdings_date`, `available_on`, a `source` that identifies the original dated document, `issuer_weights` as a map of canonical uppercase issuer IDs to fractions of fund NAV, and `noncompany_weight` as a fraction of fund NAV. Use `LLY` for all direct and indirect Eli Lilly company exposure. Consolidate share classes and known parent aliases before upload. Do not classify incomplete holdings as noncompany exposure.

A snapshot must have been available by September 30 and the holdings date can be at most 93 days earlier. This lookback is a capstone freshness assumption. The app requires the operator to confirm the source and mapping. An incomplete snapshot contributes an unknown residual. The displayed loss range runs from identified Lilly exposure to the conservative upper bound in which all unmapped NAV is Lilly. The concentration check stays unverified if any fund remains incomplete unless a known issuer already breaches the cap. The demo does not ship a complete contemporaneous holdings file.

## Decision settings

The 5% cash floor excludes BIL. The single-company cap is 10%. The 15% annualized volatility threshold is an analyst assumption. The original 6.5% threshold remains the Project 2 constrained search's first-year net expected-return hurdle. This fixed trade comparison does not rerun that search.

The adjustable 15% base-case upside threshold is a provisional margin for forecast and discount-rate error. The adjustable 2% portfolio downside budget is a provisional limit on exposure to one Lilly-specific scenario. It is a scenario loss contribution, not a probability or a portfolio drawdown estimate. Neither value is represented as client policy.

Read the [input provenance and validation record](docs/validation-and-ai-use.md) for the historical data cutoff, accounting approximations and outstanding evidence.

## Reproduce the visible result

On a fresh launch, the September 30, 2026 demonstration should show **Defer**, a $508.31 base value, a $420.29 downside value, and 6.48% proposed annualized volatility. The issuer check should show **UNVERIFIED** with no holdings upload. The [recorded baseline](docs/evidence/baseline-2pct.png) shows the portfolio checks after the manual Downside review. For that reproduction, keep both thresholds at their defaults, select **Manual review**, choose **Downside** and **E2**, and enter the source-reviewed rationale in the [baseline export](docs/evidence/manual-baseline-2pct.json). Check your evidence, then confirm the manual review. Expect a **FAIL** at the 2.00% Lilly loss limit and an overall **Defer**. This reproduces the already completed baseline.

## Repository map

| Location | Role |
|---|---|
| `app.py` | Streamlit entry point and evidence download |
| `valuation.py`, `decision.py` | Operating scenarios, DCF, portfolio exposures and decision gates |
| `scenario_review.py` | Purdue request, citation validation and bounded retry |
| `data/` | Dated valuation inputs and Lilly adjusted prices |
| `../portfolio.py`, `../project2.py`, `../prices.csv`, `../data/` | Reused portfolio logic and frozen data |
| `docs/` | Committee memo, validation record, evidence and submission manifest |

`.env.example` lists the two variable names with empty values. The app reads environment variables from the launching shell. For an offline run, leave both unset. For a live run, use the hidden Terminal prompt above. Troubleshooting, source dates, WACC and share proxies, missing issuer coverage, and the locked experiment are recorded in the [validation record](docs/validation-and-ai-use.md).

## Independent cold run

1. Give a reviewer only the GitHub link and the revision to test. Ask them to clone it into a fresh folder and follow this README without coaching or a Purdue key.
2. Ask them to record their OS, Python version, revision, commands, elapsed time and whether installation, tests, launch and manual baseline reproduction worked.
3. Have them save a screenshot or export showing the dated result and report the first failure verbatim, if any. Record any fix and retest separately from the initial attempt.
4. Add the actual record to `docs/validation-and-ai-use.md`. Independent reproduction is pending.
