"""Portfolio checks for the fixed Lilly demonstration case."""
import csv
from collections import defaultdict
from datetime import date
from io import StringIO
from math import isclose, isfinite

from portfolio import covariance_matrix, estimate_from_csv, portfolio_volatility

START = {"BIL": 0.50, "VT": 0.40, "LLY": 0.0, "Cash": 0.10}
PROPOSED = {"BIL": 0.45, "VT": 0.40, "LLY": 0.05, "Cash": 0.10}
CASH_MIN = 0.05
ISSUER_MAX = 0.10
VOL_LIMIT = 0.15
EPS = 1e-9


def covariance_for_prices(prices, tickers, lly_text=None):
    rows = list(csv.DictReader(StringIO(prices)))
    lly = {}
    if "LLY" in tickers:
        reader = csv.DictReader(StringIO(lly_text or ""))
        if reader.fieldnames != ["Date", "LLY"]:
            raise ValueError("Lilly prices require Date,LLY columns.")
        for row in reader:
            stamp = row["Date"]
            value = float(row["LLY"])
            if stamp in lly or not isfinite(value) or value <= 0:
                raise ValueError("Lilly prices must be unique, finite and positive.")
            lly[stamp] = value
        if set(lly) != {row["Date"] for row in rows}:
            raise ValueError("Lilly dates must exactly match the 61 ETF month-end labels.")
    combined = StringIO()
    writer = csv.writer(combined)
    writer.writerow(["Date", *tickers])
    for row in rows:
        writer.writerow([row["Date"], *(lly[row["Date"]] if t == "LLY" else row[t] for t in tickers)])
    combined.seek(0)
    assets, correlations = estimate_from_csv(combined)
    if any(vol <= EPS for _, _, vol in assets):
        raise ValueError("A risky asset has insufficient price variation.")
    return covariance_matrix(assets, correlations)


def validate_holdings(document, cutoff):
    """Validate dated, long-only fund NAV fractions keyed by canonical issuer IDs."""
    if not isinstance(document, dict) or set(document) - {"BIL", "VT"}:
        raise ValueError("Holdings must be an object keyed by BIL and/or VT.")
    for fund, snapshot in document.items():
        if not isinstance(snapshot, dict):
            raise ValueError(f"{fund}: expected a holdings object.")
        observed = date.fromisoformat(snapshot["holdings_date"])
        available = date.fromisoformat(snapshot["available_on"])
        if not observed <= available <= cutoff or (cutoff - observed).days > 93:
            raise ValueError(f"{fund}: use a snapshot known by the cutoff and at most 93 days old.")
        issuers = snapshot["issuer_weights"]
        source = snapshot["source"]
        if not isinstance(source, str) or not source.strip() or not isinstance(issuers, dict):
            raise ValueError(f"{fund}: source and canonical issuer weights are required.")
        if any(not issuer or issuer != issuer.strip().upper() for issuer in issuers):
            raise ValueError(f"{fund}: use canonical uppercase issuer IDs, including LLY for Lilly.")
        values = [*issuers.values(), snapshot["noncompany_weight"]]
        if any(type(v) not in (int, float) or not isfinite(v) or not 0 <= v <= 1 for v in values):
            raise ValueError(f"{fund}: invalid NAV fraction.")
        if sum(values) > 1 + EPS:
            raise ValueError(f"{fund}: NAV fractions exceed 100%.")
    return document


def issuer_exposure(weights, holdings):
    exposure = defaultdict(float, LLY=weights["LLY"])
    unmapped = 0.0
    gaps = []
    for fund in ("BIL", "VT"):
        weight = weights[fund]
        if not weight:
            continue
        snapshot = holdings.get(fund, {})
        issuers = snapshot.get("issuer_weights", {})
        for issuer, fraction in issuers.items():
            exposure[issuer] += weight * fraction
        residual = max(0.0, 1 - sum(issuers.values()) - snapshot.get("noncompany_weight", 0))
        if residual > EPS:
            unmapped += weight * residual
            gaps.append(fund)
    if max(exposure.values()) > ISSUER_MAX + EPS:
        status = "FAIL"
    elif gaps:
        status = "UNVERIFIED"
    else:
        status = "PASS"
    return status, dict(exposure), unmapped, gaps


def assess(weights, holdings, covariance, market, scenario_value, loss_limit):
    issuer_status, exposure, unmapped, gaps = issuer_exposure(weights, holdings)
    risky_weights = [weights[t] for t in ("BIL", "VT", "LLY") if weights[t] > 0]
    vol = portfolio_volatility(risky_weights, covariance) if covariance is not None else None
    loss = None if scenario_value is None else min(1.0, max(0.0, 1 - scenario_value / market))
    lower = None if loss is None else loss * exposure["LLY"]
    upper = None if lower is None else loss * min(1.0, exposure["LLY"] + unmapped)
    if lower is None:
        loss_status = "UNVERIFIED"
    elif lower > loss_limit + EPS:
        loss_status = "FAIL"
    elif upper <= loss_limit + EPS:
        loss_status = "PASS"
    else:
        loss_status = "UNVERIFIED"
    checks = {
        "Long only and fully invested": "PASS" if min(weights.values()) >= 0 and isclose(
            sum(weights.values()), 1, abs_tol=EPS) else "FAIL",
        "Explicit cash": "PASS" if weights["Cash"] >= CASH_MIN - EPS else "FAIL",
        "Single-company exposure": issuer_status,
        "Annualized volatility (analyst assumption)": "UNVERIFIED" if vol is None else (
            "PASS" if vol <= VOL_LIMIT + EPS else "FAIL"),
        "Lilly scenario loss contribution": loss_status,
    }
    return {"checks": checks, "exposure": exposure, "unmapped": unmapped, "gaps": gaps,
            "volatility": vol, "loss_lower": lower, "loss_upper": upper}


def action(start, starting_assessment, proposed_assessment, market, base_value, upside_min,
           evidence_ready=True):
    upside = base_value / market - 1
    upside_pass = upside >= upside_min - EPS
    if evidence_ready:
        if upside_pass and all(s == "PASS" for s in proposed_assessment["checks"].values()):
            return "Buy", upside
        if start["LLY"] > 0 and all(s == "PASS" for s in starting_assessment["checks"].values()):
            return "Hold", upside
    return "Defer", upside
