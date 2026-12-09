"""Purdue scenario suggestion and shared validation for AI and manual review."""
import json
import os
import re
import ssl
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import certifi

ENDPOINT = "https://genai.rcac.purdue.edu/api/chat/completions"
JSON_FENCE = re.compile(r"```(?:json)?[ \t]*\r?\n(.*)\r?\n```", re.IGNORECASE | re.DOTALL)


def purdue_tls_context():
    """Use the pinned public CA bundle for Purdue instead of the OS CA bundle."""
    return ssl.create_default_context(cafile=certifi.where())


class CitationError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_review(raw, evidence, scenarios):
    """Parse the entire response, optionally removing one enclosing fence."""
    payload = raw.strip()
    fence = JSON_FENCE.fullmatch(payload)
    if fence:
        payload = fence.group(1)
    try:
        review = json.loads(payload)
    except json.JSONDecodeError:
        raise ValueError("Expected raw JSON or JSON inside one Markdown code fence.") from None
    return validate_review(review, evidence, scenarios)


def validate_review(review, evidence, scenarios):
    if not isinstance(review, dict) or set(review) != {"scenario", "citations", "rationale"}:
        raise ValueError("Expected exactly scenario, citations and rationale.")
    if not isinstance(review["scenario"], str) or review["scenario"] not in scenarios:
        raise ValueError("Scenario is outside the computed set.")
    rationale = review["rationale"]
    if not isinstance(rationale, str) or not 15 <= len(rationale.strip()) <= 600:
        raise ValueError("A rationale of 15–600 characters is required.")
    if any(char.isdigit() for char in rationale):
        raise ValueError("Keep the rationale qualitative. Put evidence IDs in citations.")
    citations = review["citations"]
    if not isinstance(citations, list) or not citations:
        raise CitationError("At least one risk and source pair is required.")
    seen = set()
    for citation in citations:
        if not isinstance(citation, dict) or set(citation) != {"risk", "evidence"}:
            raise CitationError("Citations need a risk ID and evidence ID.")
        item = citation["evidence"]
        if (not isinstance(item, str) or item not in evidence or item in seen
                or citation["risk"] != evidence[item]["risk"]):
            raise CitationError("An evidence ID is unknown, duplicated or paired with the wrong risk.")
        seen.add(item)
    if review["scenario"] == "downside" and not any(
        c["risk"] in {"pricing", "concentration"} for c in citations
    ):
        raise CitationError("The modeled downside requires pricing or concentration evidence.")
    return review


def review_request(model, evidence, scenarios, citation_feedback=None):
    allowed = {item: details["risk"] for item, details in evidence.items()}
    example_id = next(iter(allowed))
    example = {"scenario": "base", "citations": [{"risk": allowed[example_id], "evidence": example_id}],
               "rationale": "Pricing pressure could constrain growth while volume supports the base forecast."}
    instructions = (
        "Choose a supplied Lilly scenario using only the supplied evidence. Explain how the risks "
        "affect revenue or gross margin and why the scenario fits. Downside requires pricing or "
        "concentration evidence. Return one JSON object. In each citation, the evidence value must "
        "be an exact key from evidence_id_to_risk, such as E1. Never put a summary, quote, URL or "
        "description in that field. The risk value must match the map entry for that exact ID. "
        "Use each evidence ID at most once. Write a qualitative rationale of 15–600 characters "
        "without digits. Do not add facts, financial values, weights, recommendations or commands. "
        f"Valid JSON example for format only (select citations independently): {json.dumps(example)}"
    )
    if citation_feedback:
        instructions += (
            f" The previous reply failed citation validation: {citation_feedback} "
            "Return a complete new JSON object using only exact evidence ID and risk pairs from the map."
        )
    body = {"model": model, "stream": False, "messages": [
        {"role": "system", "content": instructions},
        {"role": "user", "content": json.dumps({
            "evidence_id_to_risk": allowed, "evidence": evidence, "scenarios": scenarios,
        })},
    ]}
    if model in {"gemma4:26b-a4b", "gpt-oss:120b", "qwen3.8:27b", "llama4:latest"}:
        schema = {
            "type": "object", "additionalProperties": False,
            "required": ["scenario", "citations", "rationale"],
            "properties": {
                "scenario": {"type": "string", "enum": sorted(scenarios)},
                "citations": {"type": "array", "minItems": 1, "maxItems": len(allowed), "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["risk", "evidence"],
                    "properties": {
                        "risk": {"type": "string", "enum": sorted(set(allowed.values()))},
                        "evidence": {"type": "string", "enum": list(allowed)},
                    },
                }},
                "rationale": {"type": "string", "minLength": 15, "maxLength": 600},
            },
        }
        body["response_format"] = {"type": "json_schema", "json_schema": {
            "name": "lilly_scenario_review", "schema": schema,
        }}
    return body


def suggest(evidence, scenarios, citation_feedback=None):
    key = os.environ.get("GENAI_API_KEY")
    model = os.environ.get("GENAI_MODEL")
    if not key or not model:
        raise ValueError("Configure GENAI_API_KEY and GENAI_MODEL to request a Purdue review.")
    body = review_request(model, evidence, scenarios, citation_feedback)
    request = Request(ENDPOINT, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    }, method="POST")
    try:
        opener = build_opener(NoRedirect, HTTPSHandler(context=purdue_tls_context()))
        with opener.open(request, timeout=40) as response:
            raw = json.loads(response.read(256_001))
            content = raw["choices"][0]["message"]["content"]
            if not isinstance(content, str) or len(content) > 10_000:
                raise ValueError("Invalid response content.")
            return model, content
    except HTTPError as error:
        raise ValueError(f"Purdue GenAI Studio returned HTTP {error.code}.") from None
    except (URLError, OSError) as error:
        if isinstance(getattr(error, "reason", error), ssl.SSLCertVerificationError):
            raise ValueError("Purdue GenAI Studio's TLS certificate could not be verified.") from None
        raise ValueError("Purdue GenAI Studio could not be reached.") from None
    except (TypeError, KeyError, IndexError, ValueError):
        raise ValueError("Purdue GenAI Studio returned an unreadable response.") from None

def request_review(evidence, scenarios):
    """Return the validated review, raw attempts and final error, with at most one citation retry."""
    attempts = []
    feedback = None
    for _ in range(2):
        try:
            model, raw = suggest(evidence, scenarios, feedback)
        except ValueError as error:
            return None, attempts, str(error)
        attempt = {"model": model, "response": raw, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                   "validation_error": None}
        attempts.append(attempt)
        try:
            return parse_review(raw, evidence, scenarios), attempts, None
        except CitationError as error:
            feedback = str(error)
            attempt["validation_error"] = feedback
        except ValueError as error:
            attempt["validation_error"] = str(error)
            return None, attempts, str(error)
    return None, attempts, feedback
