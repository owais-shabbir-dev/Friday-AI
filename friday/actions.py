import time, pyautogui
import subprocess
import webbrowser
import urllib.parse
import ctypes, datetime, os
import pygetwindow as gw
from friday import apps

APPS = apps.APPS   # list apps.json se aati hai
def open_app(name):
    app = APPS[name]
    cmd = app["open"] if isinstance(app, dict) else app[0]
    subprocess.Popen(f'start "" {cmd}', shell=True)
    return f"{name} khul raha hai"

def close_app(name):
    app = APPS[name]
    if isinstance(app, dict):
        if not app.get("closeable", True) or not app.get("process"):
            return f"{name} ko band nahi karunga (safety)"
        proc = app["process"]
    else:
        proc = app[1]
    subprocess.run(["taskkill", "/IM", proc, "/F"], capture_output=True)
    return f"{name} band kar diya"

def google_search(query):
    webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
    return f"Google par search: {query}"

def open_website(url):
    if not url.startswith("http"):
        url = "https://" + url
    webbrowser.open(url)
    return f"{url} khul rahi hai"


VK = {"up": 0xAF, "down": 0xAE, "mute": 0xAD}

def _press(vk, times=1):
    for _ in range(times):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)

def volume(direction):
    _press(VK[direction], 1 if direction == "mute" else 5)
    return f"volume {direction}"

def tell_time():
    return datetime.datetime.now().strftime("Abhi %I:%M %p hai, %A %d %B %Y")

def screenshot():
    from PIL import ImageGrab
    os.makedirs("screenshots", exist_ok=True)
    path = f"screenshots/shot_{datetime.datetime.now():%Y%m%d_%H%M%S}.png"
    ImageGrab.grab().save(path)
    return f"screenshot save ho gaya: {path}"


pyautogui.FAILSAFE = True   # mouse ko screen ke top-left corner mein le jao to sab ruk jayega
pyautogui.PAUSE = 0.3

import pygetwindow as gw
def _paste_now(text):
    """Jo window abhi khuli hai usi mein clipboard se paste (Urdu aur lamba text ke liye)."""
    import tkinter as tk
    r = tk.Tk()
    r.withdraw()
    r.clipboard_clear()
    r.clipboard_append(text)
    r.update()
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.5)
    r.destroy()
def type_text(text, window="Notepad"):
    wins = gw.getWindowsWithTitle(window)
    if wins:
        try:
            w = wins[0]
            if w.isMinimized:
                w.restore()
            w.activate()
        except Exception:
            pass
        time.sleep(1)
    else:
        print("Window nahi mili, 5 second mein khud click karo...")
        time.sleep(5)
        if text.isascii() and len(text) <= 80:
            pyautogui.write(text, interval=0.05)
        else:  # Urdu ya lamba text: pyautogui nahi likh sakta, clipboard se paste
            _paste_now(text)
    return f"type kiya: {text}"

def press(key):
    pyautogui.press(key)
    return f"{key} dabaya"

def scroll(direction):
    pyautogui.scroll(500 if direction == "up" else -500)
    return f"scroll {direction}"
def click_at(x, y):
    pyautogui.click(x, y)
    return f"click ({x}, {y})"

def hotkey(*keys):
    pyautogui.hotkey(*keys)
    return "+".join(keys) + " dabaya"
def focus_window(title):
    wins = gw.getWindowsWithTitle(title)
    if not wins:
        return False
    w = wins[0]
    try:
        if w.isMinimized:
            w.restore()
        w.activate()
    except Exception:
        pass
    time.sleep(1)
    return True
def get_clipboard():
    import tkinter as tk
    r = tk.Tk()
    r.withdraw()
    try:
        return r.clipboard_get()
    except Exception:
        return ""
    finally:
        r.destroy()

def paste_text(text, window="Notepad"):
    import tkinter as tk
    if not (window and focus_window(window)):
        print("Jahan paste karna hai wahan click karo (4 second)...")
        time.sleep(4)
    r = tk.Tk()
    r.withdraw()
    r.clipboard_clear()
    r.clipboard_append(text)
    r.update()
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.5)
    r.destroy()
    return "text paste ho gaya"
import pyperclip, ctypes

def focus_window(title):
    wins = gw.getWindowsWithTitle(title)
    if not wins:
        return False
    w = wins[0]
    try:
        if w.isMinimized:
            w.restore()
        pyautogui.press("alt")      # Windows ka foreground lock todta hai
        w.activate()
    except Exception:
        try:
            ctypes.windll.user32.SetForegroundWindow(w._hWnd)
        except Exception:
            pass
    time.sleep(1)
    return True

def paste_text(text, window="Notepad"):
    if window and not focus_window(window):
        print("Jahan paste karna hai wahan click karo (4 second)...")
        time.sleep(4)
    pyperclip.copy(text)
    time.sleep(0.3)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.5)
    return "text paste ho gaya"
def paste_text(text, window="Notepad"):
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")

    # 1) Notepad ke andar seedha likho (focus ki zaroorat nahi)
    if window and "notepad" in window.lower():
        try:
            from pywinauto import Application
            app = Application(backend="win32").connect(title_re=".*Notepad", timeout=3)
            edit = app.window(title_re=".*Notepad").child_window(class_name="Edit")
            edit.set_edit_text(edit.window_text() + text)
            return "Notepad mein likh diya"
        except Exception as e:
            print("direct likhna fail:", e)

    # 2) Clipboard se paste, lekin pehle check karo ky sahi window aage hai
    import win32gui, pyperclip
    if window and not focus_window(window):
        print("Jahan paste karna hai wahan click karo (4 second)...")
        time.sleep(4)
    title = win32gui.GetWindowText(win32gui.GetForegroundWindow())
    if window and window.lower() not in title.lower():
        return f"ERROR: {window} aage nahi aaya (abhi aage: {title})"
    pyperclip.copy(text)
    time.sleep(0.3)
    pyautogui.hotkey("ctrl", "v")
    return "text paste ho gaya"