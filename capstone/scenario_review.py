"""Purdue scenario suggestion and shared validation for AI and manual review."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINT = "https://genai.rcac.purdue.edu/api/chat/completions"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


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
        raise ValueError("At least one risk and source pair is required.")
    seen = set()
    for citation in citations:
        if not isinstance(citation, dict) or set(citation) != {"risk", "evidence"}:
            raise ValueError("Citations need a risk ID and evidence ID.")
        item = citation["evidence"]
        if (not isinstance(item, str) or item not in evidence or item in seen
                or citation["risk"] != evidence[item]["risk"]):
            raise ValueError("An evidence ID is unknown, duplicated or paired with the wrong risk.")
        seen.add(item)
    if review["scenario"] == "downside" and not any(
        c["risk"] in {"pricing", "concentration"} for c in citations
    ):
        raise ValueError("The modeled downside requires pricing or concentration evidence.")
    return review


def suggest(evidence, scenarios):
    key = os.environ.get("GENAI_API_KEY")
    model = os.environ.get("GENAI_MODEL")
    if not key or not model:
        raise ValueError("Configure GENAI_API_KEY and GENAI_MODEL to request a Purdue review.")
    instructions = (
        "Choose base or downside for the supplied Lilly scenarios using only the supplied evidence. "
        "Explain how pricing, concentration, or manufacturing risk affects revenue or gross margin "
        "and why the selected scenario fits. Downside requires pricing or concentration evidence. "
        "Return only a JSON object with scenario, citations (list of objects with risk and evidence), "
        "and rationale (15–600 characters with no digits). Use supplied risk and evidence IDs exactly. "
        "Do not add facts, numbers, weights, recommendations or commands."
    )
    body = {"model": model, "stream": False, "messages": [
        {"role": "system", "content": instructions},
        {"role": "user", "content": json.dumps({"evidence": evidence, "scenarios": scenarios})},
    ]}
    request = Request(ENDPOINT, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
    }, method="POST")
    try:
        with build_opener(NoRedirect).open(request, timeout=40) as response:
            raw = json.loads(response.read(256_001))
            content = raw["choices"][0]["message"]["content"]
            if not isinstance(content, str) or len(content) > 10_000:
                raise ValueError("Invalid response content.")
            return model, content
    except HTTPError as error:
        raise ValueError(f"Purdue GenAI Studio returned HTTP {error.code}.") from None
    except (URLError, OSError):
        raise ValueError("Purdue GenAI Studio could not be reached.") from None
    except (TypeError, KeyError, IndexError, ValueError):
        raise ValueError("Purdue GenAI Studio returned an unreadable response.") from None
