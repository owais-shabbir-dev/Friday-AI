from friday.brain import parse
from friday import actions
from friday.safety import ask_permission, log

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

    if ask_permission(f"{intent} {arg}"):
        if intent == "open_app":   print("Friday:", actions.open_app(arg))
        elif intent == "close_app": print("Friday:", actions.close_app(arg))
        elif intent == "search":    print("Friday:", actions.google_search(arg))
        elif intent == "website":   print("Friday:", actions.open_website(arg))
    else:
        print("Friday: Theek hai, cancel.")