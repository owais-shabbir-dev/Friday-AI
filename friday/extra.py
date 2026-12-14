from friday import actions, llm
from friday.safety import ask_permission

WRITE_SYS = ("You write ready-to-use text only. No preface, no explanation, "
             "no quotes around it. Reply in the language the user asks in.")

def _show(text):
    print("\n--- Friday ne likha ---\n" + text + "\n-----------------------")

def write(prompt):
    text = llm.ask(prompt, WRITE_SYS)
    _show(text)
    if ask_permission("yeh text paste karun (Notepad ya active window mein)"):
        return actions.paste_text(text)
    return "paste cancel (text upar print ho chuka hai)"

def reply(tone):
    msg = actions.get_clipboard()
    if not msg.strip():
        return "Clipboard khali hai. Pehle jis message ka reply dena hai use copy karo (Ctrl+C)."
    text = llm.ask(f"Message I received:\n{msg}\n\nWrite a {tone or 'polite and short'} reply.", WRITE_SYS)
    _show(text)
    if ask_permission("yeh reply paste karun (jahan click karoge wahan)"):
        return actions.paste_text(text, window=None)
    return "paste cancel"

def chat(q):
    return llm.ask(q)

HANDLERS = {"write": write, "reply": reply, "chat": chat}
NO_PERMISSION = {"write", "reply", "chat"}  # likhna safe hai, paste se pehle alag permission

def parse_extra(text):
    t = text.lower().strip()
    if t.startswith(("write ", "draft ", "compose ")):
        return "write", text.strip().split(" ", 1)[1]
    if t.startswith("reply"):
        return "reply", text.strip()[5:].strip()
    if t.startswith(("ask ", "chat ", "batao ")):
        return "chat", text.strip().split(" ", 1)[1]
    return None