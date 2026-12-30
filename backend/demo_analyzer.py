"""Offline keyword-rule analyser. NOT AI.

Used when no API key is set, or when the user asks for it after an AI failure,
so the app can still be demonstrated. English only and deliberately simple.
"""
import re

VAGUE = {
    "modern": ("design style", "Which websites or apps have the look you like?"),
    "secure": ("security expectations", "What needs protecting, such as logins, payments or personal data?"),
    "user-friendly": ("usability", "Who will use it, and what must be easy for them?"),
    "user friendly": ("usability", "Who will use it, and what must be easy for them?"),
    "soon": ("timeline", "What exact date do you need it by?"),
    "asap": ("timeline", "What exact date do you need it by?"),
    "quickly": ("timeline", "What exact date do you need it by?"),
    "fast": ("speed", "Do you mean quick delivery or a quick-loading product?"),
    "simple": ("scope", "Which features must be included, and which can wait?"),
    "attractive": ("design style", "Can you share examples of designs you find attractive?"),
    "professional": ("design style", "Can you share an example of the style you mean?"),
    "cheap": ("budget", "What budget range do you have in mind?"),
    "affordable": ("budget", "What budget range do you have in mind?"),
    "scalable": ("expected load", "How many users do you expect in the first year?"),
    "etc": ("unlisted features", "Can you list everything you included under 'etc'?"),
}

# (label, pattern that shows it was stated, question, deliverable)
TOPICS = [
    ("Budget", r"(₹|\$|€|£|\brs\.?\s?\d|\binr\b|\blakhs?\b|\bbudget (is|of)\b)",
     "What is your budget range?", "Agreed budget and payment milestones"),
    ("Exact deadline", r"(\bwithin \d+|\bin \d+ (days?|weeks?|months?)|\bdeadline (is|of)\b|\bby (monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may \d|june|july|august|september|october|november|december)|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
     "What is the target delivery date?", "Delivery timeline"),
    ("Target platform", r"\b(web ?site|web ?app|android|ios|iphone|mobile|desktop|windows)\b",
     "Should this run on the web, Android, iOS or desktop?", "Supported platforms list"),
    ("User roles and login", r"\b(log ?in|sign ?up|register|registration|account|admin|role)",
     "Do users need accounts, and are there different roles such as admin?", "User roles and permissions"),
    ("Design preferences", r"\b(colou?rs?|logo|brand|theme|figma|reference)",
     "Do you have a logo, brand colours or reference designs?", "Approved screen designs"),
    ("Hosting and maintenance", r"\b(host|hosting|domain|server|maintenance|support after)",
     "Who handles hosting, the domain and maintenance after launch?", "Hosting and maintenance plan"),
]

SHOP = r"\b(buy|sell|shop|store|e-?commerce|order|cart|checkout|product)"
INTENT = r"\b(need|needs|want|wants|should|must|require|requires|build|create|make|develop|able to|can)\b"
FILLER = {"i", "we", "it", "a", "an", "the", "make", "and", "to", "be", "is", "complete",
          "want", "need", "should", "must", "please", "also", "very", "finish", "looking"}
OPPOSITES = [
    (r"\bno (log ?in|registration|sign ?up)\b|without (log ?in|registration|sign ?up)",
     r"\bmust (log ?in|register|sign ?up)\b|\b(user|customer) accounts?\b",
     "The request both rules out and asks for user accounts."),
    (r"\bno (online )?payments?\b|without (online )?payments?",
     r"\bpay (online|by card|with)\b|\bpayment gateway\b",
     "The request both rules out and asks for online payments."),
]


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", text) if s.strip()]


def analyze_offline(text):
    confirmed, unclear, missing, questions, deliverables, contradictions = [], [], [], [], [], []
    lower = text.lower()
    seen = set()

    for sentence in _sentences(text):
        low = sentence.lower()
        hits = [w for w in VAGUE if re.search(rf"\b{re.escape(w)}\b", low)]
        for word in hits:
            topic, question = VAGUE[word]
            if word in seen:
                continue
            seen.add(word)
            unclear.append({
                "text": f"\"{word}\": {topic} not defined",
                "evidence": sentence,
                "why": "This word can mean different things and cannot be measured.",
            })
            questions.append(question)
        meaningful = [w for w in re.findall(r"[a-z0-9-]+", low) if w not in FILLER and w not in hits]
        if re.search(INTENT, low) and len(meaningful) >= 2:
            confirmed.append({"text": sentence.rstrip(".!;"), "evidence": sentence})

    topics = list(TOPICS)
    if re.search(SHOP, lower):
        topics += [
            ("Payment method", r"\b(upi|razorpay|stripe|paypal|cash on delivery|cod|card payment|net ?banking)\b",
             "Which payment methods should be supported?", "Payment gateway choice"),
            ("Product categories and inventory", r"\b(categor|inventory|stock)",
             "What products will you sell, and how should stock be managed?", "Product and inventory list"),
        ]
    for label, pattern, question, deliverable in topics:
        deliverables.append(deliverable)
        if not re.search(pattern, lower):
            missing.append({"text": label, "why": "Needed for planning, but not stated."})
            questions.append(question)

    for first, second, description in OPPOSITES:
        a, b = re.search(first, lower), re.search(second, lower)
        if a and b:
            contradictions.append({"description": description, "evidence": [a.group(0), b.group(0)]})

    return {
        "project_title": "Project brief (offline draft)",
        "summary": "Draft produced by keyword rules. Review every item carefully.",
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "contradictions": contradictions,
        "questions": questions[:10],
        "deliverables": ["Signed-off feature list", *deliverables],
    }
