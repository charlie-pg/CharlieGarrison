import unittest

from capstone.valuation import dcf, discount_rate, forecast


class ValuationTests(unittest.TestCase):
    def test_capm_and_wacc_hand_check(self):
        # 80% equity at 10%, 20% debt at 3.75% after tax.
        result = discount_rate(0.04, 0.05, 1.2, 0.05, 0.25, 80, 20)
        self.assertAlmostEqual(result["wacc"], 0.0875)

    def test_operating_forecast_hand_check(self):
        historical = {"revenue": 100, "ppe": 50, "capex": 10, "rd": 10,
                      "working_assets": [30], "working_liabilities": [10]}
        parameters = {"depreciation_rate": 0.10, "sga_to_gross_profit": 0.20}
        scenario = {"first_revenue": 120, "growth": [0.25], "gross_margin": 0.50}
        first, second = forecast(historical, parameters, scenario, 0.25)
        # Year 1: EBIT 36; NOPAT 27; D&A 5; capex 12; NWC increase 4.
        self.assertAlmostEqual(first["fcff"], 16)
        # Year 2: beginning PPE 57; NOPAT 33.75; capex 15; NWC increase 6.
        self.assertAlmostEqual(second["fcff"], 18.45)

    def test_dcf_hand_check_and_terminal_guard(self):
        # Forecast PV 100, terminal PV 1,000, net debt 50 and 10 shares.
        result = dcf([110], 0.10, 0, 20, 70, 10)
        self.assertAlmostEqual(result["per_share"], 105)
        self.assertAlmostEqual(result["enterprise"], 1100)
        with self.assertRaises(ValueError):
            dcf([110], 0.10, 0.10, 20, 70, 10)

    def test_stub_prorates_first_flow_and_times_terminal_value(self):
        # No terminal flow. First year's remaining quarter is worth 100 at zero WACC.
        result = dcf([400, 0], 0, -0.01, 0, 0, 1, 0.25)
        self.assertAlmostEqual(result["per_share"], 100)
