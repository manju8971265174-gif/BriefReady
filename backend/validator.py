"""Checks the AI answer before anyone sees it.

The key rule: an evidence phrase is shown only if it really is in the request.
"""
import re

MAX_ITEMS = 40
MAX_TEXT = 500


class ValidationError(Exception):
    pass


def _clean(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:MAX_TEXT]


def _normalise_with_map(text):
    """Lower-case, unify quotes and spaces; remember each character's position."""
    swaps = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'}
    chars, positions = [], []
    for index, char in enumerate(text):
        char = swaps.get(char, char)
        if char.isspace():
            if not chars or chars[-1] == " ":
                continue
            char = " "
        for lowered in char.lower():
            chars.append(lowered)
            positions.append(index)
    return "".join(chars), positions


def find_evidence(source, phrase):
    """Return the exact slice of `source` matching `phrase`, or "" if absent."""
    if not isinstance(phrase, str):
        return ""
    needle = _normalise_with_map(phrase.strip().strip("\"'\u201c\u201d").strip())[0].strip()
    if len(needle) < 2:
        return ""
    haystack, positions = _normalise_with_map(source)
    # Match whole words only, so "app" is not found inside "happy".
    start_edge = r"(?<![a-z0-9])" if re.match(r"[a-z0-9]", needle[0]) else ""
    end_edge = r"(?![a-z0-9])" if re.match(r"[a-z0-9]", needle[-1]) else ""
    match = re.search(start_edge + re.escape(needle) + end_edge, haystack)
    if not match:
        return ""
    return source[positions[match.start()] : positions[match.end() - 1] + 1]


def _list(data, key):
    value = data.get(key)
    if not isinstance(value, list):
        raise ValidationError(f"'{key}' is missing or not a list")
    return value[:MAX_ITEMS]


def _strings(data, key):
    cleaned = [_clean(v) for v in _list(data, key)]
    return list(dict.fromkeys(v for v in cleaned if v))  # drop blanks and repeats


def validate(data, source):
    """Return a safe, complete brief built from the raw AI dictionary."""
    if not isinstance(data, dict):
        raise ValidationError("result is not an object")

    confirmed, unclear, missing, contradictions = [], [], [], []

    for item in _list(data, "confirmed"):
        if not isinstance(item, dict) or not _clean(item.get("text")):
            continue
        evidence = find_evidence(source, item.get("evidence"))
        if evidence:
            confirmed.append({"text": _clean(item["text"]), "evidence": evidence})
        else:  # cannot be "confirmed" without proof
            unclear.append({
                "text": _clean(item["text"]),
                "evidence": "",
                "why": "No matching phrase was found in the request. Verify with the client.",
            })

    for item in _list(data, "unclear"):
        if not isinstance(item, dict) or not _clean(item.get("text")):
            continue
        unclear.append({
            "text": _clean(item["text"]),
            "evidence": find_evidence(source, item.get("evidence")),
            "why": _clean(item.get("why")),
        })

    for item in _list(data, "missing"):
        if isinstance(item, dict) and _clean(item.get("text")):
            missing.append({"text": _clean(item["text"]), "why": _clean(item.get("why"))})

    for item in _list(data, "contradictions"):
        if not isinstance(item, dict) or not _clean(item.get("description")):
            continue
        phrases = item.get("evidence") if isinstance(item.get("evidence"), list) else []
        found = [find_evidence(source, p) for p in phrases]
        contradictions.append({
            "description": _clean(item["description"]),
            "evidence": [p for p in found if p],
        })

    brief = {
        "project_title": _clean(data.get("project_title")) or "Untitled project",
        "summary": _clean(data.get("summary")),
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "contradictions": contradictions,
        "questions": _strings(data, "questions"),
        "deliverables": _strings(data, "deliverables"),
    }
    if not (confirmed or unclear or missing):
        raise ValidationError("result contains no requirements")
    return brief
