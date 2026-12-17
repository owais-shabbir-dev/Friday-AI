import json
import os
import sounddevice as sd
import numpy as np
from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)
RATE = 16000
# models folder 'friday' ke andar hai, aur kisi bhi gehrai par mil jayega
MODEL_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
_model = None

def _find_model():
    for root, dirs, _ in os.walk(MODEL_ROOT):
        if "am" in dirs and "conf" in dirs:   # Vosk model ki pehchan
            return root
    return None

def _load():
    global _model
    if _model is None:
        path = _find_model()
        if not path:
            raise FileNotFoundError(f"Vosk model nahi mila: {MODEL_ROOT}")
        print("Model mila:", path)
        _model = Model(path)
    return _model

def listen(seconds=6):
    print(f"Sun raha hoon ({seconds} second)... bolo!")
    rec = KaldiRecognizer(_load(), RATE)
    audio = sd.rec(int(seconds * RATE), samplerate=RATE, channels=1, dtype="int16")
    sd.wait()
    rec.AcceptWaveform(audio.tobytes())
    return json.loads(rec.FinalResult()).get("text", "").strip()