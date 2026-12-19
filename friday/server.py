"""Friday ka local server (sirf 127.0.0.1) aur uska page friday/web/index.html."""
import json
import os
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from friday import config

TOKEN = secrets.token_hex(16)     # har launch par naya: doosri websites localhost se kaam nahi le sakti
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "index.html")
S = {"runs": {}, "stop": False, "busy": threading.Lock(), "ping": 0.0, "bye": 0.0}


def _state(_):
    from friday import llm
    return {"providers": llm.status(), "private": llm.is_private()}


def _private(d):
    from friday import llm
    llm.set_private(bool(d.get("on")))
    return _state(d)


def _plan(d):
    from friday import core
    text = (d.get("text") or "").strip()
    if not text:
        return {"error": "Kuch likho ya bolo"}
    try:
        steps, how = core.to_steps(text)
        if not steps:
            return {"error": f"Plan nahi ban saka ({how}). Dobara likho."}
        if len(steps) == 1 and steps[0]["tool"] in ("chat", "time"):
            return {"answer": str(core.HANDLERS[steps[0]["tool"]](steps[0]["arg"]))}
    except Exception as e:
        return {"error": f"Plan nahi ban saka: {e}"}
    return {"goal": text, "steps": steps, "how": how}


def _worker(rid, goal, steps):
    from friday import core, db
    run, failed = S["runs"][rid], False
    try:
        run_id = db.start_run(goal, steps)
        for i, s in enumerate(steps, 1):
            if S["stop"]:
                run["ev"].append({"i": i, "text": "Stop dabaya gaya, ruk gaya", "mark": "❌"})
                failed = True
                break
            tool, arg = s["tool"], s["arg"]
            for _ in (1, 2):
                result, v = core.run_step(tool, arg)
                db.log_step(run_id, i, tool, arg, result, v)
                if v is not False and v != "error":
                    break
            label = " ".join(arg) if isinstance(arg, list) else str(arg)
            run["ev"].append({"i": i, "text": f"{tool} {label[:60]}: {str(result)[:160]}",
                              "mark": "✅" if v is True else ("➖" if v is None else "❌")})
            if v is False or v == "error":
                failed = True
                break
        db.finish_run(run_id, "failed" if failed else "done")
    except Exception as e:
        run["ev"].append({"i": 0, "text": f"Error: {e}", "mark": "❌"})
        failed = True
    run["failed"], run["done"], S["stop"] = failed, True, False
    S["busy"].release()


def _run(d):
    if not S["busy"].acquire(blocking=False):
        return {"error": "Pehle se ek plan chal raha hai"}
    rid = secrets.token_hex(4)
    S["runs"][rid] = {"ev": [], "done": False, "failed": False}
    threading.Thread(target=_worker, args=(rid, d["goal"], d["steps"]), daemon=True).start()
    return {"id": rid}


def _stop(_):
    S["stop"] = True
    return {"ok": True}


def _quick(d):
    from friday import core
    return {"text": str(core.HANDLERS[d["tool"]](d.get("arg", "")))}


def _paste(d):
    from friday import actions
    return {"text": str(actions.paste_text(d["text"], window=None if d.get("here") else "Notepad"))}


def _history(_):
    with sqlite3.connect(os.path.join(config.ROOT, "friday.db")) as c:
        rows = c.execute("select id, goal, status, started from runs order by id desc limit 30").fetchall()
    return {"runs": rows}


def _write(d):
    from friday import writing
    if d.get("mode") == "reply":
        return writing.reply(d.get("text", ""), d.get("tone", ""), d.get("lang", "auto"),
                             stream=True, instruction=d.get("hint", ""))
    return writing.compose(d.get("text", ""), d.get("kind", "auto"), d.get("lang", "auto"),
                           d.get("tone") or writing.DEFAULT_TONE, stream=True)


def _refine(d):
    from friday import writing
    return writing.refine(d.get("draft", ""), d.get("action", ""), stream=True)


JSON_ROUTES = {"/api/plan": _plan, "/api/run": _run, "/api/stop": _stop, "/api/quick": _quick,
               "/api/paste": _paste, "/api/private": _private}
STREAM_ROUTES = {"/api/write": _write, "/api/refine": _refine}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):        # pythonw mein stderr nahi hota
        pass

    def _host_ok(self):
        return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

    def _send(self, obj, code=200, ctype="application/json; charset=utf-8"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        if self._host_ok() and self.headers.get("X-Token") == TOKEN:
            return True
        self._send({"error": "Ijazat nahi"}, 403)
        return False

    def do_GET(self):
        u = urlparse(self.path)
        if not self._host_ok():
            return self._send({"error": "host"}, 403)
        if u.path == "/":
            html = open(WEB, encoding="utf-8").read().replace("__TOKEN__", TOKEN)
            return self._send(html.encode("utf-8"), ctype="text/html; charset=utf-8")
        if not self._auth():
            return
        if u.path == "/api/state":
            return self._send(_state({}))
        if u.path == "/api/history":
            return self._send(_history({}))
        if u.path == "/api/ping":
            S["ping"], S["bye"] = time.time(), 0.0
            return self._send({"ok": True})
        if u.path.startswith("/api/run/"):
            r = S["runs"].get(u.path.rsplit("/", 1)[1])
            if not r:
                return self._send({"error": "run nahi mila"}, 404)
            n = int(parse_qs(u.query).get("since", ["0"])[0])
            return self._send({"ev": r["ev"][n:], "n": len(r["ev"]), "done": r["done"],
                               "failed": r["failed"]})
        self._send({"error": "nahi mila"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/bye":                       # window band hui (sendBeacon)
            if self._host_ok() and parse_qs(u.query).get("t") == [TOKEN]:
                S["bye"] = time.time()
            return self._send({"ok": True})
        if not self._auth():
            return
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            if u.path == "/api/voice":
                from friday import voice
                return self._send({"text": voice.transcribe_bytes(raw).strip(" .,!?")})
            d = json.loads(raw or b"{}")
            if u.path in JSON_ROUTES:
                return self._send(JSON_ROUTES[u.path](d))
            if u.path in STREAM_ROUTES:
                gen = STREAM_ROUTES[u.path](d)
                first = next(gen, "")                  # error aaye to headers se pehle pata chale
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(first.encode("utf-8"))
                self.wfile.flush()
                for chunk in gen:
                    self.wfile.write(chunk.encode("utf-8"))
                    self.wfile.flush()
                return
            self._send({"error": "nahi mila"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            self._send({"error": str(e)}, 500)


def _watch(srv):
    """Window band ho jaye (bye ke baad 8 second, ya 2 minute koi ping nahi) to server band."""
    while True:
        time.sleep(2)
        now, ping, bye = time.time(), S["ping"], S["bye"]
        if ping and (now - ping > 120 or (bye and now - bye > 8 and ping < bye)):
            srv.shutdown()
            return


def serve(port=8765):
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    srv.daemon_threads = True
    threading.Thread(target=_watch, args=(srv,), daemon=True).start()
    srv.serve_forever()