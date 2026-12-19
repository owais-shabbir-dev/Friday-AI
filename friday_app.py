"""Friday ko ek click se kholta hai: server + Edge ki app-window (terminal ke bagair).
Shortcut ke liye: python make_shortcut.py"""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
PORT = 8765
NOWIN = 0x08000000      # CREATE_NO_WINDOW


def is_up(port):
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        return True
    except OSError:
        return False


def start_ollama():
    exe = shutil.which("ollama")
    if exe and not is_up(11434):
        subprocess.Popen([exe, "serve"], creationflags=NOWIN, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)


def find_browser():
    for p in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""),
              os.environ.get("LocalAppData", "")):
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            f = os.path.join(p, rel)
            if p and os.path.exists(f):
                return f
    return shutil.which("msedge") or shutil.which("chrome")


def open_window():
    exe = find_browser()
    url = f"http://127.0.0.1:{PORT}"
    if not exe:
        import webbrowser
        return webbrowser.open(url)
    subprocess.Popen([exe, f"--app={url}", "--window-size=1180,800", "--no-first-run",
                      f"--user-data-dir={os.path.join(ROOT, '.webprofile')}"])


def main():
    if is_up(PORT):                     # Friday pehle se chal raha hai
        return open_window()
    threading.Thread(target=start_ollama, daemon=True).start()
    from friday import db, server
    db.init()
    threading.Thread(target=lambda: (time.sleep(0.8), open_window()), daemon=True).start()
    server.serve(PORT)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(os.path.join(ROOT, "friday_app.log"), "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())