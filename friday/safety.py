from datetime import datetime

def log(msg):
    with open("logs.txt", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {msg}\n")

def ask_permission(action):
    ans = input(f"Friday: '{action}' karun? (y/n): ").strip().lower()
    allowed = ans == "y"
    log(f"{action} -> {'ALLOWED' if allowed else 'DENIED'}")
    return allowed