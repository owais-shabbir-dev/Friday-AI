import re
import time
from friday import actions, vision, llm, extra, writing
from friday.brain import parse, needs_composing
from friday.planner import make_plan
from friday.verify import verify, snapshot


def _write(prompt):
    text = writing.compose(prompt)
    actions.paste_text(text)
    return "Likh kar paste kiya: " + text[:150]


def _reply(tone):
    msg = actions.get_clipboard()
    if not msg.strip():
        return "Clipboard khali hai. Pehle message copy karo (Ctrl+C)."
    text = writing.reply(msg, tone)
    actions.paste_text(text, window=None)
    return "Reply paste kiya: " + text[:150]


HANDLERS = {
    "open_app": actions.open_app,
    "close_app": actions.close_app,
    "search": actions.google_search,
    "website": actions.open_website,
    "volume_up": lambda _: actions.volume("up"),
    "volume_down": lambda _: actions.volume("down"),
    "mute": lambda _: actions.volume("mute"),
    "screenshot": lambda _: actions.screenshot(),
    "time": lambda _: actions.tell_time(),
    "type": actions.type_text,
    "press": actions.press,
    "scroll": actions.scroll,
    "click_text": vision.click_text,
    "hotkey": lambda keys: actions.hotkey(*keys),
    "read_screen": lambda _: vision.read_screen()[:500],
    "read_window": lambda t: vision.read_window_text(t.title())[:500],
    "wait": lambda s: (time.sleep(float(s)), f"{s} second ruka")[1],
    "write": _write,
    "reply": _reply,
    "chat": llm.ask,
}


_SPLIT = re.compile(r"\s+(?:and|then|phir|fir|aur|or|uske baad)\s+|\s*[,;]\s*", re.I)
_LONG_TOOLS = ("write", "chat", "reply")   # inke baad ka poora text isi ka hissa hai


def _clauses(text):
    """[(shuru ki jagah, tukra)] 'and / aur / phir / or' par tod kar."""
    out, pos = [], 0
    for m in _SPLIT.finditer(text):
        out.append((pos, text[pos:m.start()]))
        pos = m.end()
    out.append((pos, text[pos:]))
    return [(p, c) for p, c in out if c.strip()]


def _classify(clause):
    """(tool, arg, prefix_wala) ya None. prefix_wala: 'write X' / 'reply X' / 'ask X' type."""
    c = clause.strip()
    cmd = extra.parse_extra(c)
    if cmd:
        tool, arg = cmd
        if tool == "write" and not needs_composing(arg):
            return "type", arg, True    # chhota dictated text: jaisa hai waisa type
        return tool, arg, True
    intent, arg = parse(c)
    if intent in ("unknown", "exit"):
        return None
    return intent, (arg if arg is not None else ""), False


def _rule_steps(text):
    """Rules se steps; agar koi tukra samajh na aaye to None (phir planner)."""
    steps = []
    for pos, clause in _clauses(text):
        cmd = _classify(clause)
        if cmd is None:
            return None
        tool, arg, prefixed = cmd
        if tool in _LONG_TOOLS:
            rest = text[pos:].strip()      # is tukre se aakhir tak sab isi ka hissa hai
            if prefixed:                    # pehla lafz (write/reply/ask) hata do
                arg = rest[5:].strip() if tool == "reply" else rest.split(" ", 1)[1]
            else:
                arg = rest
            steps.append({"tool": tool, "arg": arg})
            break
        steps.append({"tool": tool, "arg": arg})
    return steps[:6] or None


def to_steps(text):
    """Command rules se, mushkil goal LLM planner se. (steps, tareeqa) wapas deta hai."""
    t = text.strip()
    if t.lower().startswith(("agent ", "goal ")):
        return make_plan(t.split(" ", 1)[1]), "planner"
    steps = _rule_steps(t)
    if steps:
        return steps, "rules"
    return make_plan(t), "planner"


def run_step(tool, arg):
    """(result, verified) wapas deta hai. verified: True / False / None / 'error'."""
    snapshot()
    try:
        result = HANDLERS[tool](arg)
    except Exception as e:
        return f"ERROR: {e}", "error"
    time.sleep(2.5 if tool in ("open_app", "website", "search", "write") else 1)
    return result, verify(tool, arg)