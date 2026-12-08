"""Streamlit entry point. Run with the repository root as the working directory."""
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import streamlit as st

CAPSTONE = Path(__file__).resolve().parent
ROOT = CAPSTONE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(CAPSTONE))

from project2 import benchmark_metrics, load_prices, read_signal
from decision import PROPOSED, START, action, assess, covariance_for_prices, validate_holdings
from scenario_review import suggest, validate_review
from valuation import dcf, discount_rate, forecast

inputs = json.loads((CAPSTONE / "data/inputs.json").read_text())
cutoff = date.fromisoformat(inputs["decision_date"])
evidence = inputs["evidence"]
assumptions = inputs["forecast_assumptions"]
scenarios = assumptions["scenarios"]
market = inputs["market_close"]
bridge = inputs["bridge"]
wacc_inputs = inputs["wacc_assumptions"]

st.set_page_config(page_title="Lilly allocation review", layout="wide")
st.title("Lilly allocation review")
st.caption(f"Historical demonstration · {cutoff:%B %d, %Y} · 5% purchase funded from BIL")

with st.sidebar:
    st.header("Decision thresholds")
    upside_min = st.number_input("Minimum base-case upside (%)", 0.0, 100.0, 15.0, 1.0) / 100
    loss_limit = st.number_input("Maximum Lilly portfolio loss contribution (%)", 0.0, 100.0, 2.0, 0.25) / 100
    st.caption("Provisional analyst assumptions. The upside buffer allows for valuation error. "
               "The loss budget limits the portfolio impact of one company-specific shock.")
    st.caption("5% explicit cash floor · 10% single-company cap · 15% volatility limit (analyst assumption)")
    holdings_upload = st.file_uploader("Dated issuer holdings", type="json")
    confirmed = st.checkbox("I checked the issuer sources, mapping and dates") if holdings_upload else False

quotes = load_prices((ROOT / "prices.csv").read_text())
observed, treasury_percent, age = read_signal(
    (ROOT / "data/dgs10-2026-09-30.csv").read_text(), cutoff
)
benchmark = benchmark_metrics(quotes, 60)
shares = (bridge["cover_shares"] - bridge["trust_shares_at_fy25"]
          + bridge["q2_diluted_eps_shares"] - bridge["q2_basic_eps_shares"])
debt = bridge["current_debt"] + bridge["long_debt"]
rate = discount_rate(treasury_percent / 100, wacc_inputs["erp"], wacc_inputs["beta"],
                     wacc_inputs["debt_cost"], wacc_inputs["tax"],
                     market * shares, bridge["debt_fair_value"])
forecasts = {}
values = {}
for name, scenario in scenarios.items():
    forecasts[name] = forecast(inputs["historical"], assumptions, scenario, wacc_inputs["tax"])
    values[name] = dcf([row["fcff"] for row in forecasts[name]], rate["wacc"],
                       assumptions["terminal_growth"], bridge["cash"], debt, shares,
                       assumptions["first_year_fraction"])

decision_card = st.container()
valuation_tab, portfolio_tab, review_tab = st.tabs(["Valuation", "Portfolio", "Scenario review"])
with valuation_tab:
    st.subheader("Lilly valuation")
    for column, label, value in zip(st.columns(4), ("NYSE close", "Base value", "Downside value", "WACC"),
                                    (f"${market:,.2f}", f"${values['base']['per_share']:,.2f}",
                                     f"${values['downside']['per_share']:,.2f}", f"{rate['wacc']:.2%}")):
        column.metric(label, value)
    st.caption("Price source retrieved December 8, 2026. WACC and share bridge use provisional inputs.")
    with st.expander("Forecasts, valuation bridge and sources"):
        st.write(f"Cash ${bridge['cash']:,.0f}m and debt ${debt:,.0f}m at {bridge['balance_date']}. "
                 f"Share proxy {shares:.3f}m = {bridge['cover_shares']:.3f}m on {bridge['share_date']} "
                 f"less {bridge['trust_shares_at_fy25']}m trust shares at FY2025 plus "
                 f"{bridge['q2_diluted_eps_shares'] - bridge['q2_basic_eps_shares']:.1f}m Q2 EPS dilution.")
        st.write(f"WACC weights {rate['equity_weight']:.2%} equity and {1-rate['equity_weight']:.2%} debt. "
                 f"Cost of equity {rate['cost_equity']:.2%} uses {treasury_percent:.2f}% Treasury "
                 f"(observation {observed}, {age} day old), {wacc_inputs['beta']:.2f} assumed beta "
                 f"and {wacc_inputs['erp']:.2%} ERP. After-tax debt cost {rate['after_tax_debt']:.2%}.")
        for name, rows in forecasts.items():
            value = values[name]
            st.write(f"**{name.title()}** · Enterprise ${value['enterprise']:,.0f}m · "
                     f"Equity ${value['equity']:,.0f}m · Terminal PV {value['terminal_share']:.1%} of EV")
            st.dataframe(rows, hide_index=True)
        for label, url in inputs["sources"].items():
            st.markdown(f"[{label}]({url})")

with review_tab:
    st.subheader("Review the evidence and select a scenario")
    for item, details in evidence.items():
        st.markdown(f"**{item} · {details['risk']}** · {details['summary']} "
                    f"[Source]({inputs['sources'][details['source']]})")
    if st.button("Request Purdue GenAI Studio review"):
        st.session_state.pop("ai_review", None)
        st.session_state.pop("ai_original", None)
        st.session_state.pop("accepted_ai", None)
        st.session_state.pop("ai_error", None)
        try:
            with st.spinner("Requesting a Purdue review…"):
                model, raw = suggest(evidence, scenarios)
            st.session_state["ai_original"] = {"model": model, "response": raw,
                                               "timestamp_utc": datetime.now(timezone.utc).isoformat()}
            st.session_state["ai_review"] = validate_review(json.loads(raw), evidence, scenarios)
        except ValueError as error:
            st.session_state["ai_error"] = str(error)
    if ai_error := st.session_state.get("ai_error"):
        st.warning(f"Purdue review unavailable or rejected. {ai_error}")
    original = st.session_state.get("ai_original")
    ai_review = st.session_state.get("ai_review")
    if original:
        with st.expander("Original Purdue response"):
            st.code(original["response"], language="json")
    mode = st.radio("Decision input", ["No review", "Purdue review", "Manual review"])
    review = None
    correction = ""
    if mode == "Purdue review":
        if ai_review and st.checkbox("I verified that the cited evidence supports the rationale", key="accepted_ai"):
            review = ai_review
        elif not ai_review:
            st.info("Request a Purdue review or use the manual evidence review.")
    elif mode == "Manual review":
        def reset_manual_confirmation():
            st.session_state.pop("accepted_manual", None)

        chosen = st.selectbox("Scenario", list(scenarios), index=None, on_change=reset_manual_confirmation)
        citations = st.multiselect("Supporting evidence", list(evidence), on_change=reset_manual_confirmation)
        rationale = st.text_area("Qualitative rationale", max_chars=600, on_change=reset_manual_confirmation)
        if original:
            correction = st.text_area("Explain why the original response was corrected or rejected")
        if st.checkbox("I verified the manual rationale against the cited evidence", key="accepted_manual"):
            try:
                review = validate_review({"scenario": chosen, "citations": [
                    {"risk": evidence[item]["risk"], "evidence": item} for item in citations
                ], "rationale": rationale}, evidence, scenarios)
                if original and not correction.strip():
                    raise ValueError("Document the correction or rejection before using a replacement.")
            except ValueError as error:
                review = None
                st.warning(str(error))
    if review:
        st.success(f"Accepted scenario · {review['scenario'].title()}")
        st.write(review["rationale"])

holdings = {}
proposed_covariance = covariance_for_prices(
    quotes, ("BIL", "VT", "LLY"), (CAPSTONE / "data/lly-adjusted-monthly.csv").read_text()
)
with portfolio_tab:
    st.subheader("Before and after the proposed purchase")
    st.table([{"Asset": asset, "Starting": f"{weight:.0%}", "Proposed": f"{PROPOSED[asset]:.0%}"}
              for asset, weight in START.items()])
    if holdings_upload:
        try:
            holdings = validate_holdings(json.loads(holdings_upload.getvalue()), cutoff)
            st.write({fund: snapshot["source"] for fund, snapshot in holdings.items()})
        except (ValueError, KeyError, TypeError) as error:
            st.warning(f"Issuer file could not be used. {error}")
    else:
        st.info("Upload as-of BIL and VT issuer holdings to verify concentration and indirect Lilly exposure.")
    st.caption("Volatility uses 60 aligned monthly adjusted returns through September 2026. "
               "The price snapshots were retrieved after the cutoff.")
    selected_value = values[review["scenario"]]["per_share"] if review else None
    starting = assess(START, holdings, covariance_for_prices(quotes, ("BIL", "VT")),
                      market, selected_value, loss_limit)
    proposed = assess(PROPOSED, holdings, proposed_covariance, market, selected_value, loss_limit)
    st.table([{"Check": label, "Starting": status, "Proposed": proposed["checks"][label]}
              for label, status in starting["checks"].items()])
    for label, result in (("Starting", starting), ("Proposed", proposed)):
        volatility = "unverified" if result["volatility"] is None else f"{result['volatility']:.2%}"
        bounds = ("awaiting scenario review" if result["loss_lower"] is None else
                  f"{result['loss_lower']:.2%}–{result['loss_upper']:.2%} of NAV")
        st.write(f"**{label}** · Volatility {volatility} · Known Lilly {result['exposure']['LLY']:.2%} · "
                 f"Unmapped fund NAV {result['unmapped']:.2%} · Lilly loss contribution {bounds}")
    st.caption(f"40% BIL / 60% VT benchmark · annualized historical return {benchmark['gross']:.2%} · "
               f"volatility {benchmark['vol']:.2%}. Project 2's 6.5% modeled search hurdle is contextual here.")

recommendation, upside = action(START, starting, proposed, market, values["base"]["per_share"],
                                upside_min, evidence_ready=confirmed and bool(review))
with decision_card:
    st.metric("Demonstration result", recommendation)
    st.write(f"Base valuation upside {upside:+.1%} versus a {upside_min:.1%} minimum.")
    failures = [f"{label} ({status.lower()})" for label, status in proposed["checks"].items()
                if status != "PASS"]
    if upside < upside_min:
        failures.append("base valuation upside below minimum")
    if not review:
        failures.append("no accepted scenario review")
    if not confirmed:
        failures.append("portfolio evidence review incomplete")
    if failures:
        st.caption("Gate results · " + " · ".join(failures))

if original or review or ai_error:
    review_tab.download_button("Download review evidence", json.dumps({
        "case_date": cutoff.isoformat(), "original_purdue": original, "mode": mode,
        "accepted_review": review, "correction_or_rejection": correction, "purdue_error": ai_error,
        "base_upside": upside, "minimum_upside": upside_min, "maximum_lilly_loss": loss_limit,
        "scenario_per_share": selected_value, "proposed_loss_lower": proposed["loss_lower"],
        "proposed_loss_upper": proposed["loss_upper"], "proposed_checks": proposed["checks"],
        "demonstration_result": recommendation,
    }, indent=2), "scenario-review.json", "application/json")
