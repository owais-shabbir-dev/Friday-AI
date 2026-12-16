import time
import cv2
import numpy as np
import pyautogui
import pytesseract
import pytesseract
from friday import config

pytesseract.pytesseract.tesseract_cmd = config.tesseract_path()
SCALE = 2  # image 2x bari karke parhte hain, phir coordinates wapas chhote karte hain

def capture():
    img = pyautogui.screenshot()
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

def preprocess(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_CUBIC)
    if gray.mean() < 127:          # dark theme: rang ulta kar do
        gray = cv2.bitwise_not(gray)
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return bw

def read_screen():
    return pytesseract.image_to_string(preprocess(capture()))

def find_text(target):
    """Screen par text dhundo, uska center (x, y) wapas do."""
    data = pytesseract.image_to_data(preprocess(capture()), output_type=pytesseract.Output.DICT)
    target = target.lower()
    for i, word in enumerate(data["text"]):
        if word.strip() and target in word.lower() and float(data["conf"][i]) > 40:
            x = (data["left"][i] + data["width"][i] // 2) // SCALE
            y = (data["top"][i] + data["height"][i] // 2) // SCALE
            return x, y
    return None

def click_text(target):
    time.sleep(3)  # jis window par click karna ho use aage le aao
    pos = find_text(target)
    if not pos:
        return f"'{target}' screen par nahi mila"
    pyautogui.click(*pos)
    return f"'{target}' par click kiya {pos}"
from friday.actions import focus_window

def _clipboard_text():
    import tkinter as tk
    r = tk.Tk()
    r.withdraw()
    try:
        return r.clipboard_get()
    except Exception:
        return ""
    finally:
        r.destroy()

def read_window_text(title="Notepad"):
    # 1) pywinauto: window ke andar sab controls mein text dhundo
    try:
        from pywinauto import Desktop
        for w in Desktop(backend="uia").windows(title_re=f".*{title}.*"):
            for el in w.descendants():
                if el.element_info.control_type in ("Edit", "Document"):
                    try:
                        text = el.get_value()
                    except Exception:
                        text = el.window_text()
                    if text and text.strip():
                        return text
    except Exception as e:
        print("pywinauto:", e)

    # 2) clipboard: window aage lao, sab select karke copy karo
    if focus_window(title):
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.2)
        pyautogui.hotkey("ctrl", "c")
        time.sleep(0.3)
        text = _clipboard_text()
        if text.strip():
            return text
        # 3) aakhri raasta: OCR
        return read_screen()
    return f"'{title}' window nahi mili"