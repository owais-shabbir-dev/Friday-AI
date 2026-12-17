"""Teeno free providers aur local Ollama ko ek ek karke test karta hai.
Chalao:  python check_keys.py
Keys .env se aati hain; ye script kisi key ko print nahi karti.
Agar kisi model ka naam galat ho (404), to wo apni key ke available models ki list dikhati hai."""
import time

import requests

from friday import config, llm

MSG = [{"role": "user", "content": "Reply with just the word: OK"}]
SKIP = ("whisper", "orpheus", "guard", "tts", "embed", "image", "imagen", "veo", "audio")


def list_models(p, limit=15):
    try:
        r = requests.get(p["base"] + "/models", headers=llm._headers(p), timeout=15)
        ids = [m.get("id", "").replace("models/", "") for m in r.json().get("data", [])]
    except (requests.RequestException, ValueError, AttributeError):
        return []
    return [i for i in ids if i and not any(x in i.lower() for x in SKIP)][:limit]


def main():
    for p in llm.CLOUD + [llm._local()]:
        name = p["name"]
        if not p.get("local") and not config.get(p["key"]):
            print(f"⚪ {name:11s} key nahi mili (.env mein {p['key']} khali hai)")
            continue
        t0 = time.time()
        try:
            r = llm._post(p, MSG, 0, False, False)
            text = r.json()["choices"][0]["message"]["content"].strip()
            print(f"🟢 {name:11s} chal raha hai ({llm._model_of(p)}, {time.time() - t0:.1f}s): {text[:30]!r}")
        except llm._Fail as e:
            hint = {401: "key galat ya band hai", 403: "key galat ya is mulk/account par band hai",
                    404: "model ka naam galat", 429: "limit khatam, thori der baad",
                    500: "provider par abhi load hai, thori der baad dobara",
                    502: "provider par abhi load hai, thori der baad dobara",
                    503: "provider par abhi load hai (key theek lagti hai), thori der baad dobara"
                    }.get(e.status, "")
            print(f"🔴 {name:11s} HTTP {e.status} -> {hint or str(e)[:120]}")
            if e.status == 404 and not p.get("local"):
                ids = list_models(p)
                if ids:
                    print(f"   {name} ke available models (inme se .env mein {p['model_env']}= likho):")
                    for i in ids:
                        print("    -", i)
        except requests.RequestException as e:
            print(f"🔴 {name:11s} connect nahi hua: {type(e).__name__}")
        except (KeyError, IndexError, ValueError):
            print(f"🔴 {name:11s} jawab ka format ajeeb tha")


if __name__ == "__main__":
    main()