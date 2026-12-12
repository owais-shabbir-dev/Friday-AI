from friday.classifier import predict
from friday.actions import APPS

EXIT_WORDS   = ["exit", "quit", "bye", "khuda hafiz", "allah hafiz"]
SEARCH_WORDS = ["search", "google", "dhundo", "dhoondo", "talash", "find"]
CLOSE_WORDS  = ["close", "band", "bnd", "kill"]
OPEN_WORDS   = ["open", "kholo", "khol", "chalao", "start", "run"]
FILLER = set(SEARCH_WORDS + ["karo", "kro", "kar", "do", "pe", "par", "on",
          "for", "me", "mein", "ki", "ka", "ko", "about", "friday"])

VOLUME_WORDS = ["volume", "awaz", "awaaz", "sound", "mute"]
DOWN_WORDS = ["down", "kam", "ghatao", "decrease", "halka", "neechi", "quiet"]

def has(text, words):
    return any(w in text for w in words)

def parse(text):
    """Return (intent, argument)"""
    original = text.strip()
    text = original.lower()

    # --- computer control (original case chahiye type ke liye) ---
    if text.startswith(("type ", "likho ")):
        return "type", original.split(" ", 1)[1]
    if text in ("enter", "press enter", "enter dabao"):
        return "press", "enter"
    if "scroll" in text:
        return "scroll", ("up" if ("up" in text or "upar" in text) else "down")

    # --- screen aur click ---
    if text in ("screen padho", "read screen", "screen par kya hai"):
        return "read_screen", None
    if text.startswith(("read ", "padho ")):
        return "read_window", original.split(" ", 1)[1]
    if text.startswith(("click ", "dabao ")):
        return "click_text", original.split(" ", 1)[1]
    if text.startswith(("ctrl ", "hotkey ", "alt ")):
        keys = [k for k in text.replace("+", " ").split() if k not in ("hotkey", "dabao")]
        return "hotkey", keys

    # --- baqi commands ---
    if has(text, EXIT_WORDS):
        return "exit", None

    if has(text, SEARCH_WORDS):
        query = " ".join(w for w in text.split() if w not in FILLER)
        return "search", query

    if "screenshot" in text or "screen shot" in text:
        return "screenshot", None

    if has(text, VOLUME_WORDS):
        if "mute" in text:
            return "mute", None
        if has(text, DOWN_WORDS):
            return "volume_down", None
        return "volume_up", None

    if has(text, ["time", "waqt", "date", "tarikh", "baje"]):
        return "time", None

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
    if intent == "volume":
        return ("volume_down" if has(text, DOWN_WORDS) else "volume_up"), None
    if intent in ("time", "screenshot", "mute"):
        return intent, None
    if intent == "exit":
        return "exit", None

    return "unknown", None