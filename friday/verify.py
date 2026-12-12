import glob
import os
import time
import cv2
import pygetwindow as gw
from friday import vision

TITLES = {"notepad": "Notepad", "calculator": "Calculator", "chrome": "Chrome",
          "vscode": "Visual Studio Code", "paint": "Paint"}

_before = None

def _small():
    return cv2.resize(cv2.cvtColor(vision.capture(), cv2.COLOR_BGR2GRAY), (480, 270))

def snapshot():
    """Action se pehle screen ki tasveer lo."""
    global _before
    _before = _small()

def screen_changed():
    if _before is None:
        return None
    diff = cv2.absdiff(_before, _small())
    return float((diff > 25).mean()) > 0.001

def _window_exists(text):
    text = text.lower()
    return any(text in t.lower() for t in gw.getAllTitles() if t.strip())

def _notepad_text():
    """Sirf parhta hai (clipboard ya Ctrl+A nahi), warna typed text select ho jata."""
    try:
        from pywinauto import Desktop
        for w in Desktop(backend="uia").windows(title_re=".*Notepad.*"):
            for el in w.descendants():
                if el.element_info.control_type in ("Edit", "Document"):
                    try:
                        t = el.get_value()
                    except Exception:
                        t = el.window_text()
                    if t:
                        return t
    except Exception:
        pass
    return None

def check(tool, arg):
    """True = pass, False = fail, None = verify nahi ho sakta."""
    if tool == "open_app":
        return _window_exists(TITLES.get(arg, arg))
    if tool == "close_app":
        return not _window_exists(TITLES.get(arg, arg))
    if tool == "website":
        name = str(arg).lower().replace("https://", "").replace("http://", "")
        name = name.replace("www.", "").split(".")[0]
        return _window_exists(name)
    if tool == "search" and arg:
        return _window_exists(str(arg).split()[0])
    if tool == "type":
        t = _notepad_text()
        return None if t is None else str(arg).strip() in t
    if tool == "screenshot":
        files = glob.glob("screenshots/*.png")
        return bool(files) and time.time() - max(os.path.getmtime(f) for f in files) < 15
    if tool in ("click_text", "hotkey", "press", "scroll"):
        return screen_changed()
    return None

def verify(tool, arg, timeout=8):
    """Har second dobara check karta hai, timeout tak."""
    end = time.time() + timeout
    result = check(tool, arg)
    while result is False and time.time() < end:
        time.sleep(1)
        result = check(tool, arg)
    return result