"""Apps ki list: apps.json se parhta hai. Nayi app add karne ke liye sirf apps.json badlo.

Har app: open (command), process (band karne ke liye), title (window ka naam, verify ke liye),
aliases (jin naamon se aap bulate ho), closeable (false ho to Friday usay band nahi karega).
"""
import json
import os
import re

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps.json")

_FALLBACK = {
    "notepad": {"open": "notepad", "process": "notepad.exe", "title": "Notepad",
                "aliases": ["notepad"]},
    "calculator": {"open": "calc", "process": "CalculatorApp.exe", "title": "Calculator",
                   "aliases": ["calculator", "calc"]},
    "chrome": {"open": "chrome", "process": "chrome.exe", "title": "Chrome",
               "aliases": ["chrome", "google chrome"]},
}


def _load():
    try:
        with open(PATH, encoding="utf-8-sig") as f:
            data = json.load(f)
        clean = {}
        for name, a in data.items():
            if isinstance(a, dict) and a.get("open"):
                a.setdefault("process", "")
                a.setdefault("title", name)
                a.setdefault("closeable", True)
                a["aliases"] = [x.lower() for x in a.get("aliases") or [name]]
                clean[name] = a
        return clean or dict(_FALLBACK)
    except (OSError, ValueError, AttributeError):
        return dict(_FALLBACK)


APPS = _load()

# lambe naam pehle: "google chrome" ko "chrome" se pehle match karna hai
_ALIASES = sorted(((al, name) for name, a in APPS.items() for al in a["aliases"]),
                  key=lambda x: -len(x[0]))


def names():
    return list(APPS)


def titles():
    return {name: a["title"] for name, a in APPS.items()}


def find_app(text):
    """Text mein se app ka asal naam (jaise 'vscode'), warna None. Poore lafz match hote hain."""
    t = (text or "").lower()
    if t in APPS:
        return t
    for alias, name in _ALIASES:
        if re.search(r"(?<![\w])" + re.escape(alias) + r"(?![\w])", t):
            return name
    return None


def closeable(name):
    return bool(APPS.get(name, {}).get("closeable", True))


def is_name(text):
    """Poora text hi kisi app ka naam ho ("notepad", "google chrome") to wo app, warna None."""
    t = re.sub(r"[^\w ]", "", (text or "").lower()).strip()
    return next((name for al, name in _ALIASES if al == t), None) or (t if t in APPS else None)