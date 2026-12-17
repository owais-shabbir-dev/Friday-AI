"""Friday ke rules ka test: python test_commands.py
Har line: (jo aap bolte/likhte ho, jo steps expected hain). Sirf rules check hote hain,
AI planner ya Windows ke koi action nahi chalte."""
import sys

CASES = [
    # --- app kholna / band karna ---
    ("open notepad", [("open_app", "notepad")]),
    ("chrome kholo", [("open_app", "chrome")]),
    ("open google chrome", [("open_app", "chrome")]),
    ("calculator chalao", [("open_app", "calculator")]),
    ("open vs code", [("open_app", "vscode")]),
    ("excel kholo", [("open_app", "excel")]),
    ("open word", [("open_app", "word")]),
    ("open file explorer", [("open_app", "explorer")]),
    ("notepad band karo", [("close_app", "notepad")]),
    ("close chrome", [("close_app", "chrome")]),
    ("notepad", [("open_app", "notepad")]),
    # --- website ---
    ("youtube.com kholo", [("website", "youtube.com")]),
    ("open google.com", [("website", "google.com")]),
    ("open youtube", [("website", "youtube.com")]),
    ("github kholo", [("website", "github.com")]),
    # --- search ---
    ("google search python", [("search", "python")]),
    ("search python tutorial", [("search", "python tutorial")]),
    ("python tutorial dhundo", [("search", "python tutorial")]),
    ("google python tutorial", [("search", "python tutorial")]),
    # --- chhote system commands ---
    ("time kya hai", [("time", "")]),
    ("kitne baje hain", [("time", "")]),
    ("screenshot lo", [("screenshot", "")]),
    ("volume up", [("volume_up", "")]),
    ("awaz kam karo", [("volume_down", "")]),
    ("mute kar do", [("mute", "")]),
    ("enter", [("press", "enter")]),
    ("scroll down", [("scroll", "down")]),
    # --- typing (jaisa hai waisa) ---
    ("type Hello from Owais", [("type", "Hello from Owais")]),
    ("likho hello", [("type", "hello")]),
    ("write hello", [("type", "hello")]),
    # --- AI se likhwana ---
    ("write short leave application", [("write", "short leave application")]),
    ("mery liya online application transcript ki mail draft kro",
     [("write", "mery liya online application transcript ki mail draft kro")]),
    ("mere liye python pe aik note likho", [("write", "mere liye python pe aik note likho")]),
    ("draft an email to my professor", [("write", "an email to my professor")]),
    ("ask machine learning kya hai", [("chat", "machine learning kya hai")]),
    # --- do kaam ek saath ---
    ("open notepad and write hello", [("open_app", "notepad"), ("type", "hello")]),
    ("notepad open kro or mail draft likho transcript ke liye",
     [("open_app", "notepad"), ("write", "mail draft likho transcript ke liye")]),
    ("open notepad and open calculator", [("open_app", "notepad"), ("open_app", "calculator")]),
    ("chrome kholo phir screenshot lo", [("open_app", "chrome"), ("screenshot", "")]),
    ("open notepad and write a leave application for tomorrow and mention fever",
     [("open_app", "notepad"),
      ("write", "a leave application for tomorrow and mention fever")]),
    # --- ML fallback: sirf wahi jo safe aur pakka ho ---
    ("take a snapshot of my screen", [("screenshot", "")]),
    ("sound badha do", [("volume_up", "")]),
    ("kya haal hai", None),
    ("what is the weather", None),
    ("tell me a joke", None),
    # --- ye lafz ke andar chhupe huye nahi pakre jane chahiye ---
    ("update my profile", None),          # 'date' lafz ke andar hai
    ("restart please", None),             # 'start' lafz ke andar hai
    ("husband ka naam kya hai", None),    # 'band' lafz ke andar hai
    ("download chrome", None),            # 'down' lafz ke andar hai
    ("open my husband", None),            # app nahi
    ("explorer band karo", None),         # safety: explorer band nahi hota
]


def main():
    from friday import core
    bad = 0
    for text, expected in CASES:
        got = core._rule_steps(text)
        got = [(s["tool"], str(s["arg"]).strip()) for s in got] if got else None
        ok = got == expected
        bad += not ok
        print(("✅" if ok else "❌"), text)
        if not ok:
            print("     chahiye:", expected)
            print("     mila   :", got)
    print(f"\n{len(CASES) - bad}/{len(CASES)} sahi")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()