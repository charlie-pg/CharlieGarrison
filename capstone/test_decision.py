import unittest
from datetime import date

from capstone.decision import PROPOSED, START, action, assess, covariance_for_prices, validate_holdings

MATRIX = [[0.01, 0, 0], [0, 0.04, 0], [0, 0, 0.09]]
CUTOFF = date(2026, 9, 30)


def fund(issuers, noncompany):
    return {"holdings_date": "2026-09-29", "available_on": "2026-09-30",
            "source": "Synthetic fixture", "issuer_weights": issuers,
            "noncompany_weight": noncompany}


class DecisionTests(unittest.TestCase):
    def test_volatility_exposure_and_downside_known_answers(self):
        holdings = validate_holdings({"BIL": fund({}, 1), "VT": fund({"LLY": 0.05}, 0.95)}, CUTOFF)
        result = assess(PROPOSED, holdings, MATRIX, 100, 75, 0.02)
        # Sigma = sqrt((.45*.10)^2 + (.40*.20)^2 + (.05*.30)^2).
        self.assertAlmostEqual(result["volatility"], 0.09300537618869138)
        # Exposure is 5% direct + 2% through VT. At a 25% shock, loss is 1.75%.
        self.assertAlmostEqual(result["exposure"]["LLY"], 0.07)
        self.assertAlmostEqual(result["loss_lower"], 0.0175)
        self.assertAlmostEqual(result["loss_upper"], 0.0175)
        self.assertEqual(result["checks"]["Lilly scenario loss contribution"], "PASS")

    def test_contradiction_valuation_clears_but_concentration_blocks_buy(self):
        holdings = {"BIL": fund({}, 1), "VT": fund({"LLY": 0.15}, 0.85)}
        candidate = assess(PROPOSED, holdings, MATRIX, 100, 120, 0.02)
        self.assertAlmostEqual(candidate["exposure"]["LLY"], 0.11)
        self.assertEqual(candidate["checks"]["Single-company exposure"], "FAIL")
        decision, upside = action(START, {}, candidate, 100, 120, 0.15)
        self.assertAlmostEqual(upside, 0.20)
        self.assertEqual(decision, "Defer")

    def test_scenario_choice_materially_changes_action(self):
        holdings = {"BIL": fund({}, 1), "VT": fund({"LLY": 0.05}, 0.95)}
        base = assess(PROPOSED, holdings, MATRIX, 100, 120, 0.02)
        downside = assess(PROPOSED, holdings, MATRIX, 100, 60, 0.02)
        self.assertEqual(action(START, {}, base, 100, 120, 0.15)[0], "Buy")
        self.assertEqual(action(START, {}, downside, 100, 120, 0.15)[0], "Defer")
        self.assertEqual(action(START, {}, base, 100, 120, 0.15, evidence_ready=False)[0], "Defer")

    def test_missing_holdings_and_prices_remain_unverified(self):
        result = assess(PROPOSED, {}, None, 100, 75, 0.02)
        self.assertAlmostEqual(result["unmapped"], 0.85)
        self.assertAlmostEqual(result["loss_lower"], 0.0125)
        self.assertAlmostEqual(result["loss_upper"], 0.225)
        for check in ("Single-company exposure", "Annualized volatility (analyst assumption)",
                      "Lilly scenario loss contribution"):
            self.assertEqual(result["checks"][check], "UNVERIFIED")

    def test_future_holdings_and_misaligned_prices_rejected(self):
        with self.assertRaises(ValueError):
            validate_holdings({"VT": dict(fund({}, 1), available_on="2026-10-01")}, CUTOFF)
        with self.assertRaises(ValueError):
            covariance_for_prices("Date,BIL,VT\n2026-09-30,1,1\n", ("BIL", "VT", "LLY"),
                                  "Date,LLY\n2026-10-31,100\n")

    def test_existing_compliant_position_can_hold(self):
        holdings = {"BIL": fund({}, 1), "VT": fund({}, 1)}
        existing = assess(PROPOSED, holdings, MATRIX, 100, 98, 0.02)
        self.assertEqual(action(PROPOSED, existing, existing, 100, 98, 0.15)[0], "Hold")
