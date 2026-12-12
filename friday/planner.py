import json
import requests

URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:1.5b"

ALLOWED = {"open_app", "close_app", "search", "website", "type", "press", "hotkey",
           "click_text", "scroll", "read_window", "screenshot", "volume_up",
           "volume_down", "mute", "time", "wait"}

SYSTEM = """You are Friday, a Windows desktop agent. Break the user's goal into steps.
Reply ONLY with JSON: {"steps": [{"tool": "...", "arg": "..."}]}

Tools:
- open_app: arg is one of notepad, calculator, chrome, vscode, paint
- close_app: same app names
- search: arg is the search query (opens Google)
- website: arg is a domain like youtube.com
- type: arg is the exact text to type into the open Notepad
- press: arg is a key like enter, tab, esc
- hotkey: arg is a list of keys like ["ctrl","s"]
- click_text: arg is visible on-screen text to click
- scroll: arg is up or down
- read_window: arg is window title like Notepad
- screenshot, volume_up, volume_down, mute, time: arg is ""
- wait: arg is seconds as a number

Examples:
Goal: open notepad and write hello
{"steps": [{"tool": "open_app", "arg": "notepad"}, {"tool": "type", "arg": "hello"}]}
Goal: search python tutorial on google then take a screenshot
{"steps": [{"tool": "search", "arg": "python tutorial"}, {"tool": "wait", "arg": "3"}, {"tool": "screenshot", "arg": ""}]}
Keep plans short (max 6 steps). Use only the tools above."""

def make_plan(goal):
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": goal}],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0},
    }
    r = requests.post(URL, json=payload, timeout=180)
    content = r.json()["message"]["content"]
    steps = json.loads(content).get("steps", [])

    clean = []
    for s in steps[:6]:
        tool, arg = s.get("tool"), s.get("arg", "")
        if tool not in ALLOWED:
            continue
        if tool == "hotkey" and isinstance(arg, str):
            arg = arg.replace("+", " ").replace(",", " ").split()
        clean.append({"tool": tool, "arg": arg})
    return clean