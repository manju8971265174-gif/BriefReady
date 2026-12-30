"""Checks that your Gemini key works.  Run: python check_ai.py  (inside .venv)"""
import logging
import sys

from backend.ai_service import AIError, analyze_with_gemini
from backend.config import Config
from backend.validator import ValidationError, validate

SAMPLE = "I need an e-commerce website with a modern design. Make it secure and complete it soon."

logging.basicConfig(level=logging.WARNING, format="%(message)s")

if not Config.GEMINI_API_KEY:
    sys.exit("No key found. Put GEMINI_API_KEY=your_key in the .env file.")
try:
    raw, model = analyze_with_gemini(SAMPLE, Config.GEMINI_API_KEY, Config.GEMINI_MODELS)
    brief = validate(raw, SAMPLE)
except (AIError, ValidationError) as exc:
    sys.exit(f"FAILED: {exc}")
print(f"OK: {model} answered.")
for group in ("confirmed", "unclear", "missing"):
    print(f"  {group}: {len(brief[group])} items")
