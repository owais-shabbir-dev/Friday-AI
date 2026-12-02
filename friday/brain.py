from friday.classifier import predict
from friday.actions import APPS

EXIT_WORDS   = ["exit", "quit", "bye", "khuda hafiz", "allah hafiz"]
SEARCH_WORDS = ["search", "google", "dhundo", "dhoondo", "talash", "find"]
CLOSE_WORDS  = ["close", "band", "bnd", "kill"]
OPEN_WORDS   = ["open", "kholo", "khol", "chalao", "start", "run"]
FILLER = set(SEARCH_WORDS + ["karo", "kro", "kar", "do", "pe", "par", "on",
          "for", "me", "mein", "ki", "ka", "ko", "about", "friday"])

def has(text, words):
    return any(w in text for w in words)

def parse(text):
    """Return (intent, argument)"""
    text = text.lower().strip()

    if has(text, EXIT_WORDS):
        return "exit", None

    if has(text, SEARCH_WORDS):
        query = " ".join(w for w in text.split() if w not in FILLER)
        return "search", query

    app = next((a for a in APPS if a in text), None)

    if has(text, CLOSE_WORDS) and app:
        return "close_app", app

    if has(text, OPEN_WORDS):
        site = next((w for w in text.split() if "." in w), None)
        if site:
            return "website", site
        if app:
            return "open_app", app

    # Fallback: ML guess
    intent, conf = predict(text)
    words = text.split()
    extra = {"ke", "bare", "batao", "mujhe", "please", "go", "to", "visit", "look", "up"}

    if intent in ("open_app", "close_app") and app:
        return intent, app
    if intent == "website":
        site = next((w for w in words if "." in w), None)
        if site:
            return "website", site
    if intent == "search":
        query = " ".join(w for w in words if w not in FILLER and w not in extra)
        if query:
            return "search", query
    if intent == "exit":
        return "exit", None

    return "unknown", None