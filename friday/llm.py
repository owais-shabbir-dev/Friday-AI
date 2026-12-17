"""Friday ka LLM layer.

Tarteeb: Gemini -> Groq -> OpenRouter (free) -> local Ollama.
Agar koi provider fail ho (limit, internet, galat key) to agla khud chal jata hai.
Private mode mein sirf local model use hota hai, kuch bahar nahi jata.
"""
import json
import re
import time

import requests

from friday import config

LOCAL_URL = config.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
LOCAL_MODEL = config.get("OLLAMA_MODEL", "qwen2.5:1.5b")

DEFAULT_SYSTEM = "You are Friday, a helpful assistant. Reply concisely."

# Priority isi tarteeb mein hai. Model ka naam .env se badal sakte ho.
# Priority isi tarteeb mein hai. Model ka naam .env se badal sakte ho.
CLOUD = [
    {"name": "gemini", "key": "GEMINI_API_KEY",
     "base": "https://generativelanguage.googleapis.com/v1beta/openai",
     "model_env": "GEMINI_MODEL", "model": "gemini-flash-latest",
     "extra": {"reasoning_effort": "low"}},
    {"name": "groq", "key": "GROQ_API_KEY",
     "base": "https://api.groq.com/openai/v1",
     "model_env": "GROQ_MODEL", "model": "openai/gpt-oss-120b",
     "extra": {"reasoning_effort": "low"}},
    {"name": "openrouter", "key": "OPENROUTER_API_KEY",
     "base": "https://openrouter.ai/api/v1",
     "model_env": "OPENROUTER_MODEL", "model": "openrouter/free", "extra": {}},
]

_cooldown = {}        # provider -> kab tak chhor dena hai (time.time())
_errors = {}          # provider -> aakhri error ka chhota matn
_private_override = None
_local_cache = (0.0, False)
last_used = ""        # aakhri jawab kis provider ne diya


class _Fail(Exception):
    def __init__(self, msg, status=0, retry_after=0):
        super().__init__(msg)
        self.status = status
        self.retry_after = retry_after


# ---------------- Private mode ----------------
def is_private():
    if _private_override is not None:
        return _private_override
    return config.get("FRIDAY_PRIVATE_MODE").lower() in ("1", "true", "yes", "on")


def set_private(flag):
    global _private_override
    _private_override = bool(flag)


# ---------------- Providers ----------------
def _cloud_ready():
    now = time.time()
    out = []
    for p in CLOUD:
        if config.get(p["key"]) and _cooldown.get(p["name"], 0) <= now:
            out.append(p)
    return out


def _local():
    return {"name": "local", "base": LOCAL_URL + "/v1", "model": LOCAL_MODEL,
            "key": "", "extra": {}, "local": True}


def _candidates():
    if is_private():
        return [_local()]
    return _cloud_ready() + [_local()]


def _model_of(p):
    if p.get("local"):
        return p["model"]
    return config.get(p["model_env"]) or p["model"]


def _headers(p):
    h = {"Content-Type": "application/json"}
    if not p.get("local"):
        h["Authorization"] = "Bearer " + config.get(p["key"])
    return h


def _body(p, messages, temperature, json_mode, stream, minimal=False):
    body = {"model": _model_of(p), "messages": messages,
            "temperature": temperature, "stream": stream}
    if not minimal:
        body.update(p.get("extra", {}))
        if json_mode:
            body["response_format"] = {"type": "json_object"}
    return body


def _timeout(p):    
    return (5, 300) if p.get("local") else (5, 20)


def _post(p, messages, temperature, json_mode, stream):
    url = p["base"] + "/chat/completions"
    r = None
    for minimal in (False, True):
        r = requests.post(url, headers=_headers(p), timeout=_timeout(p), stream=stream,
                          json=_body(p, messages, temperature, json_mode, stream, minimal))
        # 400 aksar extra option par hota hai: ek dafa saada body ke saath dobara
        if r.status_code != 400:
            break
    if not r.ok:
        ra = 0
        try:
            ra = int(float(r.headers.get("Retry-After", 0)))
        except (TypeError, ValueError):
            pass
        raise _Fail(f"HTTP {r.status_code}: {r.text[:160]}", r.status_code, ra)
    return r


def _mark_failed(p, err):
    name = p["name"]
    if isinstance(err, _Fail):
        msg, status = str(err), err.status
        if status == 429:
            wait = min(max(err.retry_after, 60), 600)
        elif status in (401, 403):
            wait = 3600      # galat ya band key
        elif status in (400, 404):
            wait = 600       # model ka naam masla
        elif status >= 500:
            wait = 90        # provider par load
        else:
            wait = 30
    else:
        wait = 120 if isinstance(err, requests.Timeout) else 30
        msg = f"{type(err).__name__}: {str(err)[:120]}"
    _errors[name] = msg
    if not p.get("local"):
        _cooldown[name] = time.time() + wait


def _clean(text):
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    return text.strip()


def _extract_json(text):
    text = _clean(text)
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        return json.loads(text)
    except ValueError:
        pass
    m = re.search(r"\{.*\}", text, flags=re.S)
    if m:
        return json.loads(m.group(0))
    raise ValueError("JSON nahi mila")


def _summary():
    if not _errors:
        return "koi provider chala nahi"
    return "; ".join(f"{k}: {v}" for k, v in _errors.items())


def _chat(messages, temperature, json_mode=False, check=None):
    global last_used
    tried = []
    for p in _candidates():
        try:
            r = _post(p, messages, temperature, json_mode, False)
            text = _clean(r.json()["choices"][0]["message"]["content"])
            if not text:
                raise ValueError("khali jawab")
            result = text
            if json_mode:
                result = _extract_json(text)
                if check and not check(result):
                    raise ValueError("JSON ka shakal galat")
            last_used = p["name"]
            _errors.pop(p["name"], None)
            return result
        except (_Fail, requests.RequestException, ValueError, KeyError, IndexError) as e:
            _mark_failed(p, e)
            tried.append(p["name"])
    raise RuntimeError("Koi AI jawab nahi de saka (" + ", ".join(tried) + "). "
                       "Ollama chalao ya internet/keys check karo. " + _summary())


# ---------------- Public API ----------------
def ask(prompt, system=DEFAULT_SYSTEM, temperature=0.7):
    """Text jawab. Purana signature wahi hai, baqi code ko badalna nahi parta."""
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    return _chat(msgs, temperature)


def ask_json(prompt, system=DEFAULT_SYSTEM, temperature=0, check=None):
    """JSON jawab (dict/list). check(obj) False de to agla provider try hota hai."""
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    return _chat(msgs, temperature, json_mode=True, check=check)


def ask_stream(prompt, system=DEFAULT_SYSTEM, temperature=0.7):
    """Jawab tukron mein (generator). Streamlit mein st.write_stream(llm.ask_stream(...))."""
    global last_used
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    tried = []
    for p in _candidates():
        started = False
        try:
            r = _post(p, msgs, temperature, False, True)
            in_think = False
            for raw in r.iter_lines(decode_unicode=True):
                if not raw or not raw.startswith("data:"):
                    continue
                data = raw[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
                except (ValueError, KeyError, IndexError):
                    continue
                if "<think>" in delta:
                    in_think, delta = True, delta.split("<think>")[0]
                if in_think:
                    if "</think>" in delta:
                        in_think, delta = False, delta.split("</think>", 1)[1]
                    else:
                        delta = ""
                if delta:
                    started = True
                    last_used = p["name"]
                    yield delta
            if started:
                _errors.pop(p["name"], None)
                return
            raise ValueError("khali jawab")
        except (_Fail, requests.RequestException, ValueError) as e:
            if started:          # beech mein toot gaya, jo mil chuka wahi theek
                return
            _mark_failed(p, e)
            tried.append(p["name"])
    raise RuntimeError("Koi AI jawab nahi de saka (" + ", ".join(tried) + "). " + _summary())


# ---------------- Status (sidebar ke liye) ----------------
def local_ok():
    global _local_cache
    t, ok = _local_cache
    if time.time() - t < 10:
        return ok
    try:
        ok = requests.get(LOCAL_URL + "/api/tags", timeout=2).ok
    except requests.RequestException:
        ok = False
    _local_cache = (time.time(), ok)
    return ok


def status():
    """[{'name', 'icon', 'note'}] har provider ka haal."""
    rows, now = [], time.time()
    private = is_private()
    for p in CLOUD:
        n = p["name"]
        if private:
            icon, note = "⚪", "private mode mein band"
        elif not config.get(p["key"]):
            icon, note = "⚪", "key nahi (.env)"
        elif _cooldown.get(n, 0) > now:
            icon, note = "🟠", f"ruka hua: {_errors.get(n, '')[:60]}"
        else:
            icon, note = "🟢", "tayyar"
        rows.append({"name": n, "icon": icon, "note": note})
    rows.append({"name": "local", "icon": "🟢" if local_ok() else "🔴",
                 "note": f"{LOCAL_MODEL} chal raha hai" if local_ok()
                 else "Ollama band hai ('ollama serve')"})
    return rows