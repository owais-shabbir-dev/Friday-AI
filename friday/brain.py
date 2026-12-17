"""Rules se command samajhna. Ab lafz-by-lafz (token) matching hoti hai, substring nahi:
'time' kisi lafz ke andar mil kar galat command nahi banata."""
import re

from friday import apps
from friday.classifier import predict

EXIT_WORDS = {"exit", "quit", "bye", "goodbye"}
EXIT_PHRASES = ("khuda hafiz", "allah hafiz")
SEARCH_WORDS = {"search", "dhundo", "dhoondo", "talash", "find", "lookup"}
CLOSE_WORDS = {"close", "band", "bnd", "kill"}
OPEN_WORDS = {"open", "kholo", "khol", "kholna", "chalao", "start", "run", "launch"}
FILLER = SEARCH_WORDS | {"google", "karo", "kro", "kar", "do", "dein", "pe", "par", "on",
                         "for", "me", "mein", "ki", "ka", "ko", "about", "friday",
                         "please", "plz"}
VOLUME_WORDS = {"volume", "awaz", "awaaz", "sound", "mute"}
DOWN_WORDS = {"down", "kam", "ghatao", "decrease", "halka", "neechi", "quiet", "lower"}
TIME_WORDS = {"time", "waqt", "date", "tarikh", "baje"}

SITES = {"youtube": "youtube.com", "facebook": "facebook.com", "gmail": "mail.google.com",
         "github": "github.com", "linkedin": "linkedin.com", "instagram": "instagram.com",
         "twitter": "x.com", "google": "google.com", "whatsapp": "web.whatsapp.com",
         "drive": "drive.google.com", "maps": "maps.google.com", "chatgpt": "chatgpt.com",
         "claude": "claude.ai"}

# "mail likho", "leave application draft kro" jaisi writing requests
WRITE_VERBS = {"likho", "likh", "likhna", "likhein", "likhdo", "write", "draft", "compose",
               "banao", "bnao", "bana"}
WRITE_NOUNS = {"mail", "email", "e-mail", "note", "notes", "letter", "application",
               "darkhwast", "message", "msg", "cv", "resume", "essay", "paragraph", "post",
               "caption", "bio", "poem", "story", "speech", "summary", "khat"}

_DOMAIN = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?")


def words(text):
    """Chhote lafzon ki list; aage peeche ke ., , ! ? hata deta hai."""
    out = []
    for w in re.findall(r"[a-z0-9_.@:/'-]+", (text or "").lower()):
        w = w.strip(".,:;!?'-")
        if w:
            out.append(w)
    return out


def needs_composing(text):
    """True: AI se likhwana hai. False: chhota dictated text hai, jaisa hai waisa type karo."""
    w = words(text)
    return len(w) > 4 or bool(set(w) & WRITE_NOUNS)


def is_write_request(text):
    w = words(text)
    if not w or w[0] in OPEN_WORDS | CLOSE_WORDS | SEARCH_WORDS or set(w) & SEARCH_WORDS:
        return False
    return bool(set(w) & WRITE_VERBS) and bool(set(w) & WRITE_NOUNS)


def parse(text):
    """Return (intent, argument)"""
    original = text.strip()
    low = original.lower()
    w = words(low)
    ws = set(w)

    # --- computer control (original case chahiye type ke liye) ---
    if low.startswith("type "):
        return "type", original.split(" ", 1)[1]
    if low.startswith("likho "):
        rest = original.split(" ", 1)[1]
        return ("write", original) if needs_composing(rest) else ("type", rest)
    if low in ("enter", "press enter", "enter dabao"):
        return "press", "enter"
    if "scroll" in ws:
        return "scroll", ("up" if ws & {"up", "upar"} else "down")

    # --- screen aur click ---
    if low in ("screen padho", "read screen", "screen par kya hai"):
        return "read_screen", None
    if low.startswith(("read ", "padho ")):
        return "read_window", original.split(" ", 1)[1]
    if low.startswith(("click ", "dabao ")):
        return "click_text", original.split(" ", 1)[1]
    if low.startswith(("ctrl ", "hotkey ", "alt ")):
        keys = [k for k in low.replace("+", " ").split() if k not in ("hotkey", "dabao")]
        return "hotkey", keys

    # --- AI se likhwana (mail, note, application...) ---
    if is_write_request(low):
        return "write", original

    # --- baqi commands ---
    if ws & EXIT_WORDS or any(p in low for p in EXIT_PHRASES):
        return "exit", None

    domain = next((x for x in w if _DOMAIN.fullmatch(x)), None)
    opening = bool(ws & OPEN_WORDS)
    app = apps.find_app(low)

    search = bool(ws & SEARCH_WORDS) or (
        "google" in ws and not opening and not domain and app != "chrome")
    if search:
        query = " ".join(x for x in original.split() if x.strip(".,!?").lower() not in FILLER)
        return "search", query

    if "screenshot" in ws or "screen shot" in low:
        return "screenshot", None

    if ws & VOLUME_WORDS:
        if "mute" in ws:
            return "mute", None
        return ("volume_down" if ws & DOWN_WORDS else "volume_up"), None

    if ws & TIME_WORDS:
        return "time", None

    if ws & CLOSE_WORDS and app:
        return ("close_app", app) if apps.closeable(app) else ("unknown", None)

    if opening:
        if domain:
            return "website", domain
        if app:
            return "open_app", app
        site = next((SITES[x] for x in w if x in SITES), None)
        if site:
            return "website", site

    # sirf app ka naam likha ho ("notepad", "google chrome")
    if apps.is_name(low):
        return "open_app", apps.is_name(low)

    # Fallback: ML ka andaza. Sirf wo intents jinki ghalti se nuksan nahi hota, aur
    # confidence ke saath. time aur close_app sirf rules se hote hain (ML bekar jumlon par
    # inhe chun leta tha: "kya haal hai" -> time, "download chrome" -> close_app).
    intent, conf = predict(low)
    extra = {"ke", "bare", "batao", "mujhe", "please", "go", "to", "visit", "look", "up"}

    if intent == "open_app" and app and conf >= 0.6:
        return intent, app
    if intent == "website" and domain and conf >= 0.7:
        return "website", domain
    if intent == "search" and conf >= 0.5:
        query = " ".join(x for x in w if x not in FILLER and x not in extra)
        if query:
            return "search", query
    if intent == "volume" and conf >= 0.6:
        return ("volume_down" if ws & DOWN_WORDS else "volume_up"), None
    if intent in ("screenshot", "mute") and conf >= 0.8:
        return intent, None
    if intent == "exit" and conf >= 0.9:
        return "exit", None

    return "unknown", None