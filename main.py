import time
from friday.brain import parse
from friday import actions, vision, db
from friday.planner import make_plan
from friday.verify import verify, snapshot
from friday.safety import ask_permission, log
from friday import extra

HANDLERS = {
    "open_app": actions.open_app,
    "close_app": actions.close_app,
    "search": actions.google_search,
    "website": actions.open_website,
    "volume_up": lambda _: actions.volume("up"),
    "volume_down": lambda _: actions.volume("down"),
    "mute": lambda _: actions.volume("mute"),
    "screenshot": lambda _: actions.screenshot(),
    "time": lambda _: actions.tell_time(),
    "type": actions.type_text,
    "press": actions.press,
    "scroll": actions.scroll,
    "click_text": vision.click_text,
    "hotkey": lambda keys: actions.hotkey(*keys),
    "read_screen": lambda _: vision.read_screen()[:500],
    "read_window": lambda t: vision.read_window_text(t.title())[:500],
    "wait": lambda s: (time.sleep(float(s)), f"{s} second ruka")[1],
}
HANDLERS.update(extra.HANDLERS)
NO_PERMISSION = {"time", "wait"} | extra.NO_PERMISSION  # sirf info ya intezar


def run_agent(goal):
    print("Friday: soch raha hoon (pehli dafa 10-20 second lag sakte hain)...")
    try:
        steps = make_plan(goal)
    except Exception as e:
        print("Friday: planner chala nahi:", e, "\n(Ollama chal raha hai? 'ollama serve')")
        return
    if not steps:
        print("Friday: plan nahi ban saka, goal dobara likho.")
        return

    print("\nPlan:")
    for i, s in enumerate(steps, 1):
        print(f"  {i}. {s['tool']} -> {s['arg']}")
    log(f"PLAN for '{goal}': {steps}")

    if not ask_permission("yeh poora plan chalao"):
        print("Friday: plan cancel.")
        return

    run_id = db.start_run(goal, steps)
    for i, s in enumerate(steps, 1):
        tool, arg = s["tool"], s["arg"]
        print(f"\n[{i}/{len(steps)}] {tool} {arg}")
        ok = False
        for attempt in (1, 2):
            snapshot()  # action se pehle screen ki tasveer
            try:
                result = HANDLERS[tool](arg)
                print("Friday:", result)
            except Exception as e:
                result = f"ERROR: {e}"
                print("Friday: step fail:", e)
                log(f"STEP FAILED {tool} {arg}: {e}")
                db.log_step(run_id, i, tool, arg, result, "error")
                break
            time.sleep(2.5 if tool in ("open_app", "website", "search") else 1)
            v = verify(tool, arg)
            db.log_step(run_id, i, tool, arg, result, v)
            if v is None:
                print("   (is step ko verify nahi kar sakta, aage barh raha hoon)")
                ok = True
                break
            if v:
                print("   [OK] verify ho gaya")
                log(f"VERIFIED {tool} {arg}")
                ok = True
                break
            print("   [FAIL] kaam hua nahi nazar aaya")
            log(f"VERIFY FAILED {tool} {arg}")
            if attempt == 1 and ask_permission(f"step {i} dobara try karo"):
                continue
            break
        if not ok:
            db.finish_run(run_id, "failed")
            print("Friday: plan yahan rok diya.")
            return
    db.finish_run(run_id, "done")
    print("\nFriday: plan khatam.")


db.init()
print("Friday ready. 'agent <goal>' likho multi-step kaam ke liye, 'exit' band karne ke liye.")

while True:
    text = input("\nYou (type likho, ya 'v' dabao bolne ke liye): ").strip()

    if text.lower() in ("v", "voice"):
        from friday import voice
        text = voice.listen(6).strip(" .,!?")
        if not text:
            print("Friday: kuch sunai nahi diya.")
            continue
        print("You (voice):", text)

    if text.lower().startswith(("agent ", "goal ")):
        run_agent(text.split(" ", 1)[1])
        continue

    cmd = extra.parse_extra(text)
    intent, arg = cmd if cmd else parse(text)

    if intent == "exit":
        print("Friday: Allah hafiz!")
        break
    if intent == "unknown":
        print("Friday: Samajh nahi aya. Multi-step kaam ke liye 'agent ...' likho.")
        log(f"UNKNOWN: {text}")
        continue

    if intent in NO_PERMISSION or ask_permission(f"{intent} {arg or ''}".strip()):
        print("Friday:", HANDLERS[intent](arg))
    else:
        print("Friday: Theek hai, cancel.")