import json
import os
import unittest
from unittest.mock import patch

from capstone.scenario_review import parse_review, request_review, review_request, suggest, validate_review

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

    def test_accepts_raw_json_and_single_fence(self):
        payload = json.dumps(self.review)
        for raw in (payload, f"\n```json\n{payload}\n```\n", f"```\r\n{payload}\r\n```"):
            with self.subTest(raw=raw):
                self.assertEqual(parse_review(raw, EVIDENCE, SCENARIOS), self.review)

    def test_rejects_extra_text_and_multiple_fences(self):
        fenced = f"```json\n{json.dumps(self.review)}\n```"
        for raw in (f"Here is the JSON:\n{fenced}", f"{fenced}\nDone.",
                    f"{fenced}\n{fenced}", fenced[:-3], fenced.replace("json", "text", 1)):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "one Markdown code fence"):
                parse_review(raw, EVIDENCE, SCENARIOS)

    def test_fenced_response_still_requires_valid_schema_and_citations(self):
        reviews = (
            dict(self.review, extra="unexpected"),
            dict(self.review, citations=[{"risk": "pricing", "evidence": "E9"}]),
        )
        for review in reviews:
            with self.subTest(review=review), self.assertRaises(ValueError):
                parse_review(f"```json\n{json.dumps(review)}\n```", EVIDENCE, SCENARIOS)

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

    def test_gemma_request_constrains_evidence_ids_and_includes_example(self):
        body = review_request("gemma4:26b-a4b", EVIDENCE, dict.fromkeys(SCENARIOS, {}))
        schema = body["response_format"]["json_schema"]["schema"]
        evidence_field = schema["properties"]["citations"]["items"]["properties"]["evidence"]
        self.assertEqual(evidence_field["enum"], ["E1", "E2"])
        prompt = body["messages"][0]["content"]
        self.assertIn("Never put a summary", prompt)
        example = prompt.split("select citations independently): ", 1)[1]
        self.assertEqual(parse_review(example, EVIDENCE, SCENARIOS)["scenario"], "base")

    def test_description_instead_of_id_triggers_one_retry_with_audit(self):
        invalid = json.dumps(dict(self.review, citations=[{
            "risk": "pricing", "evidence": "The company reported lower realized prices."
        }]))
        valid = json.dumps(self.review)
        with patch("capstone.scenario_review.suggest", side_effect=[("model", invalid), ("model", valid)]) as ask:
            result, attempts, error = request_review(EVIDENCE, SCENARIOS)
        self.assertEqual(result, self.review)
        self.assertIsNone(error)
        self.assertEqual([row["response"] for row in attempts], [invalid, valid])
        self.assertIn("unknown", attempts[0]["validation_error"])
        self.assertEqual(ask.call_args.args[-1], attempts[0]["validation_error"])

        with patch("capstone.scenario_review.suggest", return_value=("model", invalid)) as ask:
            result, attempts, error = request_review(EVIDENCE, SCENARIOS)
        self.assertIsNone(result)
        self.assertIsNotNone(error)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(ask.call_count, 2)

    def test_invalid_json_does_not_trigger_citation_retry(self):
        with patch("capstone.scenario_review.suggest", return_value=("model", "invalid")) as ask:
            result, attempts, error = request_review(EVIDENCE, SCENARIOS)
        self.assertIsNone(result)
        self.assertIsNotNone(error)
        self.assertEqual(attempts[0]["response"], "invalid")
        ask.assert_called_once()
