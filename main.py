from friday.brain import parse
from friday import actions
from friday.safety import ask_permission, log
from friday import vision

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
}
NO_PERMISSION = {"time"}  # sirf info, koi system change nahi

print("Friday ready. 'exit' likho band karne ke liye.")

while True:
    text = input("\nYou: ")
    intent, arg = parse(text)

    if intent == "exit":
        print("Friday: Allah hafiz!")
        break
    if intent == "unknown":
        print("Friday: Samajh nahi aya, dobara try karo.")
        log(f"UNKNOWN: {text}")
        continue

    if intent in NO_PERMISSION or ask_permission(f"{intent} {arg or ''}".strip()):
        print("Friday:", HANDLERS[intent](arg))
    else:
        print("Friday: Theek hai, cancel.")