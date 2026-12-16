"""Friday ki writing: qism (template), zubaan ka intikhab, aur draft ko behtar karna.

Do usoolon par chalta hai:
1. Formal cheezein (email, darkhwast, letter) by default English mein likhi jati hain,
   chahe aap ne request Roman Urdu mein di ho. Chat reply samne wale ki zubaan mein.
2. Jo maloomat di nahi gayi (naam, tareekh, roll number) wo [square brackets] mein
   placeholder banti hain, model apni taraf se nahi banata.
"""
import re

from friday import config, llm

DEFAULT_TONE = "polite, professional and concise"

# ---------------- Zubaan pehchanna ----------------
_ROMAN = {
    "hai", "hain", "hn", "hun", "ka", "ki", "ke", "ko", "se", "sy", "mein", "mai", "py",
    "par", "pe", "aik", "ek", "aur", "kro", "karo", "kar", "kr", "krna", "karna", "kia",
    "kya", "kyun", "kyu", "nahi", "nhi", "mujhe", "mujh", "mery", "mera", "meri", "meray",
    "apni", "apna", "aap", "yeh", "ye", "woh", "wo", "bhi", "bht", "bohat", "bohot",
    "likho", "likh", "batao", "bata", "chahiye", "chahta", "chahti", "raha", "rahi",
    "rahe", "gaya", "jana", "jaana", "hoga", "tha", "thi", "kasy", "kaise", "kaisa",
    "kese", "acha", "theek", "shukria", "jisma", "liye", "liya", "kylia", "kelye", "lye",
    "kal", "aaj", "abhi", "kuch", "koi", "sab", "lekin", "magar", "agar", "toh", "tou",
    "kaun", "kahan", "kab", "dena", "dein", "lena", "hamare", "tumhare", "aapka",
    "aapki", "salam", "assalam", "walaikum", "khair", "mubarak", "bhai", "yaar",
}
_URDU_CHARS = re.compile(r"[\u0600-\u06FF]")


def detect_lang(text):
    """'urdu' (Urdu script), 'roman' (Roman Urdu) ya 'en'."""
    text = text or ""
    letters = re.findall(r"[A-Za-z\u0600-\u06FF]", text)
    if letters and len(_URDU_CHARS.findall(text)) / len(letters) > 0.3:
        return "urdu"
    words = re.findall(r"[a-z']+", text.lower())
    hits = sum(w in _ROMAN for w in words)
    if hits >= 2 and hits / max(len(words), 1) >= 0.15:
        return "roman"
    if hits >= 1 and len(words) <= 3:
        return "roman"
    return "en"


def explicit_lang(text):
    """Request mein agar zubaan likhi ho to wo ('roman'/'urdu'/'en'), warna None."""
    t = (text or "").lower()
    if re.search(r"roman\s*(urdu|mein|me)\b|roman\b", t):
        return "roman"
    if "urdu script" in t or "\u0627\u0631\u062f\u0648" in text or \
            re.search(r"\burdu\s*(mein|me|main)\b|\bin urdu\b", t):
        return "urdu"
    if re.search(r"\benglish\s*(mein|me|main)\b|\bin english\b|\bangrezi\b", t):
        return "en"
    return None


# ---------------- Qismein ----------------
KINDS = {
    "general": {"label": "📝 Aam (jo likhwana hai)", "lang": "mirror",
                "format": "Follow the request exactly and choose the natural format for it."},
    "leave": {"label": "📅 Chhutti ki darkhwast", "lang": "en",
              "format": "A formal leave application: date line, addressee, subject line, "
                        "salutation, 2-3 short sentences (reason, date(s), request for approval), "
                        "polite closing, then the sender's name.",
              "example": "Date: [Date]\n\nThe Principal,\n[Institution Name]\n\n"
                         "Subject: Application for leave\n\nRespected Sir/Madam,\n\n"
                         "I respectfully state that I am unwell and unable to attend classes on "
                         "[Date]. I kindly request you to grant me leave for one day.\n\n"
                         "Thank you for your consideration.\n\nYours obediently,\n[Your Name]"},
    "email": {"label": "✉️ Email", "lang": "en",
              "format": "A complete email: first line 'Subject: ...', blank line, greeting, "
                        "short clear paragraphs (the request, key details, a polite next step), "
                        "closing, then the sender's name.",
              "example": "Subject: Request for official transcript\n\nDear Sir/Madam,\n\n"
                         "I hope you are well. I am writing to request my official transcript "
                         "for [Degree Program], Roll No. [Roll Number].\n\nPlease let me know "
                         "the required procedure and fee. Thank you for your time.\n\n"
                         "Kind regards,\n[Your Name]"},
    "letter": {"label": "📄 Formal letter", "lang": "en",
               "format": "A formal letter: date, recipient block, subject line, salutation, "
                         "body in short paragraphs, closing, sender's name."},
    "whatsapp": {"label": "💬 WhatsApp / chat reply", "lang": "mirror",
                 "format": "A short natural chat message (1-4 sentences). No subject line and "
                           "no formal closing."},
    "cv": {"label": "🧾 CV summary / cover letter", "lang": "en",
           "format": "A concise professional summary (3-5 sentences), or a short cover letter "
                     "if the user asks for one. Use only facts the user provided."},
    "note": {"label": "🗒️ Note", "lang": "mirror",
             "format": "Clear notes: a short title, then short bullet points starting with '- '. "
                       "No long paragraphs."},
}

KIND_ORDER = ["general", "leave", "email", "letter", "whatsapp", "cv", "note"]


def guess_kind(text):
    t = (text or "").lower()
    if re.search(r"\bleave\b|chutti|chhutti", t):
        return "leave"
    if re.search(r"\be-?mail\b|\bmail\b", t):
        return "email"
    if re.search(r"\bcv\b|resume|cover letter|\bbio\b", t):
        return "cv"
    if re.search(r"\bletter\b|\bkhat\b|darkhwast|darkhast|\bapplication\b", t):
        return "letter"
    if re.search(r"\bnotes?\b", t):
        return "note"
    return "general"


def pick_lang(kind, request, choice="auto", incoming=None):
    if choice in ("en", "roman", "urdu"):
        return choice
    found = explicit_lang(request)
    if found:
        return found
    default = KINDS.get(kind, KINDS["general"])["lang"]
    if default == "mirror":
        return detect_lang(incoming if incoming else request)
    return default


_LANG_RULE = {
    "en": "Write in clear, natural English.",
    "roman": "Write in Roman Urdu: Urdu written with the English alphabet, the way Pakistanis "
             "text and email (for example: 'Assalam o Alaikum, main aap ko ye batana chahta hn "
             "ke mujhe kal chutti chahiye.'). Be respectful and use 'aap'. Do NOT use Urdu "
             "script and do NOT write in English, except common words people keep in English "
             "(email, transcript, university).",
    "urdu": "Write in Urdu using proper Urdu script (right-to-left), for example: "
            "'\u0627\u0644\u0633\u0644\u0627\u0645 \u0639\u0644\u06cc\u06a9\u0645\u060c "
            "\u0645\u062c\u06be\u06d2 \u06a9\u0644 \u0686\u06be\u0679\u06cc "
            "\u062f\u0631\u06a9\u0627\u0631 \u06c1\u06d2\u06d4' Do not use Roman letters, "
            "except for names or technical terms that have no Urdu form.",
}


def build_system(kind, lang, tone=DEFAULT_TONE):
    k = KINDS.get(kind, KINDS["general"])
    parts = [
        "You are Friday's writing assistant. Your output is pasted straight into the user's "
        "document or message, so output ONLY the final text.",
        "No preface, no explanation, no notes, no markdown symbols (no ** and no #), and no "
        "quotation marks around the text.",
        _LANG_RULE[lang],
        f"Tone: {tone}.",
        "Format: " + k["format"],
        "Never invent personal facts (names, roll numbers, dates, addresses, phone numbers, "
        "grades). If such a detail is needed but was not given, write a placeholder in square "
        "brackets, like [Your Name] or [Date], in the same language as the text.",
    ]
    profile = config.get("FRIDAY_PROFILE")
    if profile:
        parts.append("About the sender (use only when relevant): " + profile)
    if lang == "en" and k.get("example"):
        parts.append("Example of the FORMAT only (do not copy its facts):\n" + k["example"])
    return "\n".join(parts)


# ---------------- Likhna ----------------
def resolve(request, kind="auto", lang="auto"):
    """(qism, zubaan) jo asal mein use hongi, taake UI dikha sake."""
    request = (request or "").strip()
    if kind == "auto":
        kind = guess_kind(request)
    return kind, pick_lang(kind, request, lang)


def compose(request, kind="auto", lang="auto", tone=DEFAULT_TONE, stream=False,
            temperature=0.7):
    """Naya text likhta hai. stream=True par generator wapas deta hai."""
    request = (request or "").strip()
    kind, lang = resolve(request, kind, lang)
    system = build_system(kind, lang, tone or DEFAULT_TONE)
    fn = llm.ask_stream if stream else llm.ask
    return fn("Task: " + request, system, temperature)


def reply(message, tone="", lang="auto", stream=False, temperature=0.7, instruction=""):
    """Mile hue message ka jawab. 'tone' mein lamba jumla ho to wo hidayat ban jati hai."""
    tone = (tone or "").strip()
    instruction = (instruction or "").strip()
    if not instruction and len(tone.split()) > 3:
        instruction, tone = tone, DEFAULT_TONE
    lang = pick_lang("whatsapp", instruction, lang, incoming=message)
    system = build_system("whatsapp", lang, tone or "polite and short")
    prompt = f"Message I received:\n{message}\n\nWrite my reply."
    if instruction:
        prompt += f"\nWhat my reply should say: {instruction}"
    fn = llm.ask_stream if stream else llm.ask
    return fn(prompt, system, temperature)


# ---------------- Draft behtar karna ----------------
REFINE = {
    "shorter": ("Rewrite the text below about half as long. Keep every important fact, "
                "the same language and the same format.", None),
    "formal": ("Rewrite the text below in a more formal and respectful tone. Keep the same "
               "facts, language and format.", None),
    "friendly": ("Rewrite the text below in a warmer, friendlier tone. Keep the same facts, "
                 "language and format.", None),
    "urdu": ("Translate the text below into Urdu.", "urdu"),
    "roman": ("Translate the text below into Roman Urdu.", "roman"),
    "english": ("Translate the text below into English.", "en"),
}


def refine(draft, action, stream=False, temperature=0.4):
    if action not in REFINE:
        raise ValueError("Ghalat action: " + str(action))
    instruction, lang = REFINE[action]
    rule = _LANG_RULE[lang] if lang else "Keep the language of the text."
    system = ("You edit text for the user. Output ONLY the final text: no preface, no "
              "explanation, no markdown symbols, no quotation marks around it. "
              + rule + " Keep placeholders in [square brackets] (translate their words). "
              "Do not add new facts.")
    fn = llm.ask_stream if stream else llm.ask
    return fn(instruction + "\n\nText:\n" + draft, system, temperature)