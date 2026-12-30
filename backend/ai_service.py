"""Calls the Google Gemini API over HTTPS (no extra SDK needed)."""
import json
import logging
import time

import requests

from .prompts import RESPONSE_SCHEMA, SYSTEM_PROMPT, build_user_prompt

log = logging.getLogger(__name__)
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TOTAL_TIME_LIMIT = 100  # seconds, across all attempts
# These mean "this model cannot serve us now", so try the next one.
TRY_NEXT_MODEL = {404, 429, 500, 502, 503, 504}


class AIError(Exception):
    """An error message that is safe to show to the user."""


def _payload(request_text):
    return {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": build_user_prompt(request_text)}]}],
        "generationConfig": {
            "responseFormat": {
                "text": {"mimeType": "APPLICATION_JSON", "schema": RESPONSE_SCHEMA}
            }
        },
    }


def _extract_json(body):
    try:
        parts = body["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        data = json.loads(text)
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
        raise ValueError("unreadable AI response") from exc
    if not isinstance(data, dict):
        raise ValueError("AI response is not a JSON object")
    return data


def analyze_with_gemini(request_text, api_key, models):
    """Return (raw_result_dict, model_name). Raise AIError on failure."""
    deadline = time.monotonic() + TOTAL_TIME_LIMIT
    last_error = "The AI service did not respond."

    for model in models:
        for attempt in (1, 2):  # second attempt only for a malformed answer
            remaining = deadline - time.monotonic()
            if remaining < 5:
                raise AIError(last_error)
            try:
                response = requests.post(
                    API_URL.format(model=model),
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json=_payload(request_text),
                    timeout=min(60, remaining),
                )
            except requests.RequestException as exc:
                log.warning("Network error with %s: %s", model, type(exc).__name__)
                last_error = "Could not reach the AI service. Check your internet connection."
                break

            status = response.status_code
            if status == 200:
                try:
                    return _extract_json(response.json()), model
                except ValueError:
                    log.warning("Malformed AI response from %s (attempt %s)", model, attempt)
                    last_error = "The AI returned an unreadable answer. Please try again."
                    continue

            log.warning("Gemini %s returned HTTP %s: %s", model, status, response.text[:300])
            if status in (400, 401, 403):
                raise AIError(
                    "The AI service rejected the request. Check GEMINI_API_KEY in the .env file."
                )
            last_error = (
                "The AI usage limit was reached. Wait a minute and try again."
                if status == 429
                else f"The AI service is unavailable (HTTP {status}). Please try again."
            )
            if status not in TRY_NEXT_MODEL:
                raise AIError(last_error)
            break

    raise AIError(last_error)
