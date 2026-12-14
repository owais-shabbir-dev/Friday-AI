import requests

URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:1.5b"

def ask(prompt, system="You are Friday, a helpful assistant. Reply concisely.", temperature=0.7):
    r = requests.post(URL, json={
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature},
    }, timeout=300)
    return r.json()["message"]["content"].strip()