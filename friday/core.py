import time
from friday import actions, vision, llm, extra
from friday.brain import parse
from friday.planner import make_plan
from friday.verify import verify, snapshot


def _write(prompt):
    text = llm.ask(prompt, extra.WRITE_SYS)
    actions.paste_text(text)
    return "Likh kar paste kiya: " + text[:150]


def _reply(tone):
    msg = actions.get_clipboard()
    if not msg.strip():
        return "Clipboard khali hai. Pehle message copy karo (Ctrl+C)."
    text = llm.ask(f"Message I received:\n{msg}\n\nWrite a {tone or 'polite and short'} reply.",
                   extra.WRITE_SYS)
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


def to_steps(text):
    """Chhota command rules se, lamba goal LLM planner se. (steps, tareeqa) wapas deta hai."""
    t = text.strip()
    low = f" {t.lower()} "
    if low.strip().startswith(("agent ", "goal ")):
        return make_plan(t.split(" ", 1)[1]), "planner"
    cmd = extra.parse_extra(t)
    if cmd is None and not any(w in low for w in (" and ", " then ", " phir ", " aur ")):
        intent, arg = parse(t)
        if intent not in ("unknown", "exit"):
            cmd = (intent, arg)
    if cmd:
        return [{"tool": cmd[0], "arg": cmd[1] if cmd[1] is not None else ""}], "rules"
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