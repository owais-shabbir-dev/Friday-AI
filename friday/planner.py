from friday import apps, llm

ALLOWED = {"open_app", "close_app", "search", "website", "type", "write", "press", "hotkey",
           "click_text", "scroll", "read_window", "screenshot", "volume_up",
           "volume_down", "mute", "time", "write", "wait"}

SYSTEM = """You are Friday, a Windows desktop agent. Break the user's goal into steps.
Reply ONLY with JSON: {"steps": [{"tool": "...", "arg": "..."}]}

Tools:
- open_app: arg is one of {APPS}
- close_app: same app names
- search: arg is the search query (opens Google)
- website: arg is a domain like youtube.com
- type: arg is the exact words to type, only when the user dictated those exact words
- write: arg is a short description of WHAT to write, e.g. "email to my university asking for my transcript". Friday writes it with AI and pastes it into the open Notepad. Use write (never type) whenever the user wants a mail, note, application, letter or any text composed for them. Keep the user's details and language request in arg.
- press: arg is a key like enter, tab, esc
- hotkey: arg is a list of keys like ["ctrl","s"]
- click_text: arg is visible on-screen text to click
- scroll: arg is up or down
- read_window: arg is window title like Notepad
- screenshot, volume_up, volume_down, mute, time: arg is ""
- wait: arg is seconds as a number
- write: arg describes what to write (e.g. "leave application email"); Friday writes it with AI and pastes it into Notepad. Use it for emails, letters and paragraphs; use type only for short exact text

Examples:
Goal: open notepad and write hello
{"steps": [{"tool": "open_app", "arg": "notepad"}, {"tool": "type", "arg": "hello"}]}
Goal: open notepad and write an email to my university asking for my transcript
{"steps": [{"tool": "open_app", "arg": "notepad"}, {"tool": "write", "arg": "email to my university asking for my transcript"}]}
Goal: search python tutorial on google then take a screenshot
{"steps": [{"tool": "search", "arg": "python tutorial"}, {"tool": "wait", "arg": "3"}, {"tool": "screenshot", "arg": ""}]}
Keep plans short (max 6 steps). Use only the tools above."""

SYSTEM = SYSTEM.replace("{APPS}", ", ".join(apps.names()))
def _valid(obj):
    return isinstance(obj, dict) and isinstance(obj.get("steps"), list)


def make_plan(goal):
    data = llm.ask_json(goal, SYSTEM, temperature=0, check=_valid)
    steps = data["steps"]

    clean = []
    for s in steps[:6]:
        if not isinstance(s, dict):
            continue
        tool, arg = s.get("tool"), s.get("arg", "")
        if tool not in ALLOWED:
            continue
        if tool in ("open_app", "close_app"):
            arg = apps.find_app(str(arg))
            if not arg:
                continue
        if tool == "hotkey" and isinstance(arg, str):
            arg = arg.replace("+", " ").replace(",", " ").split()
        clean.append({"tool": tool, "arg": arg})
    return clean