import cv2
import numpy as np
import pyautogui
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def capture():
    img = pyautogui.screenshot()
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

def read_screen():
    return pytesseract.image_to_string(capture())

def find_text(target):
    """Screen par text dhundo, uska center (x, y) wapas do."""
    data = pytesseract.image_to_data(capture(), output_type=pytesseract.Output.DICT)
    target = target.lower()
    for i, word in enumerate(data["text"]):
        if word.strip() and target in word.lower() and int(float(data["conf"][i])) > 40:
            x = data["left"][i] + data["width"][i] // 2
            y = data["top"][i] + data["height"][i] // 2
            return x, y
    return None

def click_text(target):
    pos = find_text(target)
    if not pos:
        return f"'{target}' screen par nahi mila"
    pyautogui.click(*pos)
    return f"'{target}' par click kiya {pos}"