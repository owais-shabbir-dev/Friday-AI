import subprocess
import webbrowser
import urllib.parse

# naam: (open command, process name close karne ke liye)
APPS = {
    "notepad":    ("notepad", "notepad.exe"),
    "calculator": ("calc", "CalculatorApp.exe"),
    "chrome":     ("chrome", "chrome.exe"),
    "vscode":     ("code", "Code.exe"),
    "paint":      ("mspaint", "mspaint.exe"),
}

def open_app(name):
    cmd, _ = APPS[name]
    subprocess.Popen(f'start "" {cmd}', shell=True)
    return f"{name} khul raha hai"

def close_app(name):
    _, proc = APPS[name]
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