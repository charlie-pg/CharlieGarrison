"""Lilly operating forecast and FCFF DCF. Currency and shares are in millions."""
from math import isfinite


def discount_rate(risk_free, erp, beta, debt_cost, tax, equity_market, debt_market):
    inputs = (risk_free, erp, beta, debt_cost, tax, equity_market, debt_market)
    if not all(map(isfinite, inputs)) or min(inputs) < 0 or tax >= 1 or equity_market <= 0:
        raise ValueError("Invalid WACC components.")
    equity_weight = equity_market / (equity_market + debt_market)
    cost_equity = risk_free + beta * erp
    after_tax_debt = debt_cost * (1 - tax)
    return {
        "equity_weight": equity_weight,
        "cost_equity": cost_equity,
        "after_tax_debt": after_tax_debt,
        "wacc": equity_weight * cost_equity + (1 - equity_weight) * after_tax_debt,
    }


def forecast(historical, assumptions, scenario, tax):
    revenue = historical["revenue"]
    ppe = historical["ppe"]
    capex_ratio = historical["capex"] / revenue
    rd_ratio = historical["rd"] / revenue
    nwc = sum(historical["working_assets"]) - sum(historical["working_liabilities"])
    nwc_ratio = nwc / revenue
    rows = []
    growth_path = [scenario["first_revenue"] / revenue - 1, *scenario["growth"]]
    for year, growth in enumerate(growth_path, start=2026):
        revenue *= 1 + growth
        gross_profit = revenue * scenario["gross_margin"]
        ebit = gross_profit * (1 - assumptions["sga_to_gross_profit"]) - revenue * rd_ratio
        depreciation = ppe * assumptions["depreciation_rate"]
        capex = revenue * capex_ratio
        next_nwc = revenue * nwc_ratio
        change_nwc = next_nwc - nwc
        ppe += capex - depreciation
        nwc = next_nwc
        rows.append({
            "year": year, "revenue": revenue, "ebit": ebit,
            "depreciation": depreciation, "capex": capex, "change_nwc": change_nwc,
            "fcff": ebit - max(0, ebit) * tax + depreciation - capex - change_nwc,
        })
    return rows


def dcf(fcff, wacc, growth, cash, debt, shares, first_year_fraction=1):
    if (not fcff or not all(map(isfinite, (*fcff, wacc, growth, cash, debt, shares, first_year_fraction)))
            or not -1 < growth < wacc or shares <= 0 or not 0 < first_year_fraction <= 1):
        raise ValueError("DCF requires finite flows, positive shares and WACC above terminal growth.")
    pv_flows = sum(
        flow * (first_year_fraction if index == 0 else 1) / (1 + wacc) ** (first_year_fraction + index)
        for index, flow in enumerate(fcff)
    )
    terminal = fcff[-1] * (1 + growth) / (wacc - growth)
    pv_terminal = terminal / (1 + wacc) ** (len(fcff) - 1 + first_year_fraction)
    enterprise = pv_flows + pv_terminal
    equity = enterprise + cash - debt
    return {"pv_flows": pv_flows, "pv_terminal": pv_terminal, "enterprise": enterprise,
            "equity": equity, "per_share": equity / shares,
            "terminal_share": pv_terminal / enterprise if enterprise > 0 else None}
