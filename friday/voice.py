"""Friday ki awaz: bola hua text mein badalna.

Do raste (FRIDAY_VOICE_ENGINE, default auto):
  groq   Groq ka Whisper (whisper-large-v3): bohat sahi, Urdu bhi, kuch install nahi karna,
         bas aap ki GROQ_API_KEY. Awaz Groq ko jati hai.
  local  faster-whisper (offline, CPU): awaz kahin nahi jati. Alag install chahiye.
  auto   Groq (agar key hai aur Private mode band hai), warna / phir local.

Default mein bola hua English text mein badal kar milta hai (task=translate): Urdu, Roman Urdu,
English, mix sab. Wajah: Friday ke commands English/Roman Urdu lafzon par chalte hain, aur
Whisper Urdu ko Urdu script mein likhta hai jise rules nahi samajhte.

.env se badal sakte ho:
  FRIDAY_VOICE_ENGINE   = auto (default) | groq | local
  FRIDAY_VOICE_TASK     = translate (default) | transcribe (jaisa bola waisa likho)
  FRIDAY_VOICE_LANG     = khali (khud pehchane) | ur | en        (sirf transcribe mein)
  FRIDAY_GROQ_STT_MODEL = khali (khud chune) | whisper-large-v3 | whisper-large-v3-turbo
  FRIDAY_WHISPER_MODEL  = base (default) | small | tiny           (sirf local ke liye)
"""
import importlib.util
import io
import os
import re
import sys
import threading
import types
import wave

import numpy as np
import requests

from friday import config, llm

RATE = 16000
ENGINE = config.get("FRIDAY_VOICE_ENGINE", "auto").lower()
TASK = config.get("FRIDAY_VOICE_TASK", "translate")
LANG = config.get("FRIDAY_VOICE_LANG") or None
WHISPER_MODEL = config.get("FRIDAY_WHISPER_MODEL", "base")
MODELS_DIR = os.path.join(config.ROOT, "friday", "models", "whisper")
GROQ_URL = "https://api.groq.com/openai/v1/audio/"

# Whisper ko ishara: kaun se lafz aa sakte hain (app ke naam, commands)
HINT = ("Friday, open Notepad, close Chrome, open Word, search Python tutorial, "
        "write an email, take a screenshot, volume up, volume down, mute.")

# Khamoshi par Whisper kabhi kabhi ye jumle bana deta hai
_GHOST = {"you", "thank you", "thanks", "thanks for watching", "thank you for watching",
          "thank you so much"}

last_engine = ""      # aakhri baar kis ne suna: "groq" ya "local"
_model = None
_lock = threading.Lock()


# ---------------- Audio ke chhote auzaar ----------------
def _wav_to_float32(data):
    """WAV bytes -> 16 kHz mono float32 array. WAV na ho (ya ajeeb format) to None."""
    try:
        with wave.open(io.BytesIO(data)) as w:
            ch, width, sr = w.getnchannels(), w.getsampwidth(), w.getframerate()
            raw = w.readframes(w.getnframes())
        if width == 2:
            x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        elif width == 4:
            x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
        elif width == 1:
            x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        else:
            return None
        if ch > 1:
            x = x[: len(x) // ch * ch].reshape(-1, ch).mean(axis=1)
        if sr != RATE and len(x):
            k = max(1, int(round(sr / RATE)))
            if k > 1:                                  # halka low-pass, phir resample
                x = np.convolve(x, np.ones(k, dtype=np.float32) / k, mode="same")
            n = int(len(x) * RATE / sr)
            x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
        return x.astype(np.float32)
    except (wave.Error, EOFError, ValueError):
        return None


def _to_wav_bytes(audio):
    """float32 array (16 kHz mono) -> WAV bytes."""
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    return buf.getvalue()


def _clean(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    plain = re.sub(r"[^\w ]", "", text.lower()).strip()
    if plain in _GHOST or "amara.org" in text.lower():
        return ""
    return text


# ---------------- Raasta 1: Groq ----------------
def _groq(data):
    key = config.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY nahi mili")
    translate = TASK == "translate"
    model = config.get("FRIDAY_GROQ_STT_MODEL") or (
        "whisper-large-v3" if translate else "whisper-large-v3-turbo")  # turbo tarjuma nahi karta
    form = {"model": model, "response_format": "json", "temperature": "0", "prompt": HINT}
    if LANG and not translate:
        form["language"] = LANG
    r = requests.post(GROQ_URL + ("translations" if translate else "transcriptions"),
                      headers={"Authorization": "Bearer " + key},
                      files={"file": ("audio.wav", data, "audio/wav")},
                      data=form, timeout=(5, 30))
    if not r.ok:
        raise RuntimeError(f"Groq {r.status_code}: {r.text[:150]}")
    return _clean(r.json().get("text", ""))


# ---------------- Raasta 2: local faster-whisper ----------------
def _load():
    global _model
    with _lock:
        if _model is None:
            try:
                import av  # noqa: F401
            except ImportError:
                # faster-whisper 'av' sirf file decode ke liye maangta hai; hum numpy array dete
                # hain, to khali shim kaafi hai (naye Python par av ke wheels nahi hote).
                sys.modules["av"] = types.ModuleType("av")
            try:
                from faster_whisper import WhisperModel
            except ImportError as e:
                raise RuntimeError(
                    "faster-whisper install nahi hai (pip install faster-whisper --no-deps, "
                    "phir pip install ctranslate2 tokenizers huggingface-hub tqdm)") from e
            os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
            _model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8",
                                  cpu_threads=4, download_root=MODELS_DIR)
    return _model


def _local(audio, data):
    arr = audio if audio is not None else io.BytesIO(data)   # WAV na ho to av chahiye
    vad = importlib.util.find_spec("onnxruntime") is not None
    segments, _info = _load().transcribe(
        arr, task=TASK, language=LANG, beam_size=1, temperature=0.0,
        vad_filter=vad, vad_parameters={"min_silence_duration_ms": 500},
        condition_on_previous_text=False, no_speech_threshold=0.6, initial_prompt=HINT)
    return _clean(" ".join(s.text.strip() for s in segments))


# ---------------- Public ----------------
def _engines():
    if ENGINE == "local" or llm.is_private():
        return ["local"]
    if ENGINE == "groq":
        return ["groq"]
    return ["groq", "local"] if config.get("GROQ_API_KEY") else ["local"]


def transcribe_bytes(data):
    """Browser (st.audio_input) se aayi recording (WAV) ko text banata hai."""
    global last_engine
    audio = _wav_to_float32(data)
    if audio is not None and (len(audio) == 0 or float(np.abs(audio).max()) < 0.01):
        return ""                                   # khamoshi: kisi ko bhejne ki zarurat nahi
    errors = []
    for eng in _engines():
        try:
            text = _groq(data) if eng == "groq" else _local(audio, data)
            last_engine = eng
            return text
        except (RuntimeError, requests.RequestException, OSError, ValueError) as e:
            errors.append(f"{eng}: {e}")
    raise RuntimeError(" | ".join(errors))


def listen(seconds=6):
    """Server wale mic se `seconds` second record kar ke text deta hai (terminal ke liye)."""
    import sounddevice as sd
    print(f"Sun raha hoon ({seconds} second)... bolo!")
    audio = sd.rec(int(seconds * RATE), samplerate=RATE, channels=1, dtype="float32")
    sd.wait()
    return transcribe_bytes(_to_wav_bytes(audio[:, 0]))