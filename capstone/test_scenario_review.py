import os
import unittest
from unittest.mock import patch

from capstone.scenario_review import suggest, validate_review

EVIDENCE = {"E1": {"risk": "pricing"}, "E2": {"risk": "execution"}}
SCENARIOS = {"base", "downside"}


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.review = {"scenario": "downside", "citations": [{"risk": "pricing", "evidence": "E1"}],
                       "rationale": "Lower realized prices could compress gross margins."}

    def test_manual_review_uses_same_guards(self):
        with patch.dict(os.environ, {"GENAI_API_KEY": "", "GENAI_MODEL": ""}):
            with self.assertRaisesRegex(ValueError, "Configure"):
                suggest(EVIDENCE, SCENARIOS)
        self.assertEqual(validate_review(self.review, EVIDENCE, SCENARIOS)["scenario"], "downside")

    def test_reject_unknown_scenario_citation_and_numeric_claim(self):
        for key, value in (
            ("scenario", "extreme"),
            ("citations", [{"risk": "pricing", "evidence": "E9"}]),
            ("citations", [{"risk": "pricing", "evidence": "E2"}]),
            ("citations", [{"risk": "execution", "evidence": "E2"}]),
            ("rationale", "Prices could fall 50 percent under this scenario."),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_review(dict(self.review, **{key: value}), EVIDENCE, SCENARIOS)
