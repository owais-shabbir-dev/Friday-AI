import glob
import hashlib
import os
import sqlite3
import time

import cv2
import pandas as pd
import requests
import streamlit as st

from friday import actions, core, db, llm, extra, vision, writing

st.set_page_config(page_title="Friday", page_icon="🤖", layout="wide")
db.init()
ss = st.session_state
ss.setdefault("msgs", [{"role": "assistant", "content":
    "Assalam o alaikum! Main **Friday** hoon. Neeche goal likho (ya sidebar mein 🎤 dabao).\n\n"
    "- `open notepad and write hello`\n- `search python tutorial`\n"
    "- `ask machine learning kya hai`\n- `write short leave application`"}])
ss.setdefault("pending", None)
ss.setdefault("draft_box", "")


def ollama_ok():
    try:
        return requests.get("http://localhost:11434/api/tags", timeout=2).ok
    except Exception:
        return False


def save_view():
    try:
        os.makedirs("screenshots", exist_ok=True)
        path = f"screenshots/view_{time.strftime('%H%M%S')}.png"
        cv2.imwrite(path, vision.capture())
        return path
    except Exception:
        return None


def q(sql, params=()):
    with sqlite3.connect("friday.db") as c:
        return pd.read_sql_query(sql, c, params=params)


def run_plan(p):
    run_id = db.start_run(p["goal"], p["steps"])
    lines, failed = [], False
    with st.chat_message("assistant"):
        with st.status("Friday kaam kar raha hai...", expanded=True) as status:
            for i, s in enumerate(p["steps"], 1):
                tool, arg = s["tool"], s["arg"]
                label = " ".join(arg) if isinstance(arg, list) else str(arg)
                st.write(f"**{i}/{len(p['steps'])}** `{tool}` {label}")
                for attempt in (1, 2):
                    result, v = core.run_step(tool, arg)
                    db.log_step(run_id, i, tool, arg, result, v)
                    if v is not False and v != "error":
                        break
                    if attempt == 1:
                        st.write("↻ dobara koshish...")
                ok = v is not False and v != "error"
                mark = "✅" if v is True else ("➖" if v is None else "❌")
                st.write(f"{mark} {str(result)[:200]}")
                lines.append(f"{i}. {mark} `{tool}` {label}")
                if not ok:
                    failed = True
                    break
            status.update(label="Rok diya (fail)" if failed else "Khatam",
                          state="error" if failed else "complete")
    db.finish_run(run_id, "failed" if failed else "done")
    head = "Plan fail hua:\n" if failed else "Plan mukammal:\n"
    ss.msgs.append({"role": "assistant", "content": head + "\n".join(lines), "image": save_view()})


# ---------------- Sidebar ----------------
with st.sidebar:
    st.title("🤖 Friday")
    st.caption("Local AI desktop agent")
    private = st.toggle("🔒 Private mode (sirf local)", value=llm.is_private())
    llm.set_private(private)
    for row in llm.status():
        st.caption(f"{row['icon']} **{row['name']}** — {row['note']}")
    if llm.last_used:
        st.caption(f"Aakhri jawab: {llm.last_used}")

    st.divider()
    st.subheader("Quick actions")
    quick = {"📸 Screenshot": ("screenshot", ""), "🕒 Time": ("time", ""),
             "🔊 Vol +": ("volume_up", ""), "🔉 Vol -": ("volume_down", ""),
             "🔇 Mute": ("mute", ""), "📝 Notepad": ("open_app", "notepad"),
             "🌐 Chrome": ("open_app", "chrome"), "🧮 Calculator": ("open_app", "calculator")}
    cols = st.columns(2)
    for i, (label, (tool, arg)) in enumerate(quick.items()):
        if cols[i % 2].button(label, key=f"q{i}"):
            st.toast(str(core.HANDLERS[tool](arg)))

    st.divider()
    if st.button("🎤 Bolo (voice)", type="primary"):
        with st.spinner("Sun raha hoon (6 second)... bolo!"):
            try:
                from friday import voice
                spoken = voice.listen(6).strip(" .,!?")
            except Exception as e:
                spoken = ""
                st.error(f"Voice error: {e}")
        if spoken:
            ss.incoming = spoken
        else:
            st.warning("Kuch sunai nahi diya")
    st.caption("Button dabane ke baad 6 second ke andar poori command bolo.")
    st.caption("🛑 Emergency stop: mouse ko screen ke top-left corner mein le jao.")

# ---------------- Main ----------------
typed = st.chat_input("Goal likho: 'open notepad and write hello', 'search python', 'ask AI kya hai'")
tab_chat, tab_write, tab_hist = st.tabs(["💬 Agent", "✍️ Writer", "📜 History"])

with tab_chat:
    incoming = typed or ss.pop("incoming", None)
    if incoming:
        ss.msgs.append({"role": "user", "content": incoming})
        with st.spinner("Soch raha hoon (pehli dafa 10-20 second)..."):
            try:
                steps, how = core.to_steps(incoming)
            except Exception as e:
                steps, how = [], f"error: {e}"
        if not steps:
            ss.msgs.append({"role": "assistant", "content": f"Plan nahi ban saka ({how}). Dobara likho."})
        elif len(steps) == 1 and steps[0]["tool"] in ("chat", "time"):
            with st.spinner("Jawab likh raha hoon..."):
                answer = core.HANDLERS[steps[0]["tool"]](steps[0]["arg"])
            ss.msgs.append({"role": "assistant", "content": str(answer)})
        else:
            ss.pending = {"goal": incoming, "steps": steps, "how": how}
            ss.msgs.append({"role": "assistant", "content": f"Plan tayyar ({how}). Neeche approve karo."})

    for m in ss.msgs:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("image") and os.path.exists(m["image"]):
                st.image(m["image"], caption="Friday ne aakhir mein yeh dekha")

    p = ss.pending
    if p:
        with st.chat_message("assistant"):
            st.markdown("**Plan:** " + p["goal"])
            for i, s in enumerate(p["steps"], 1):
                a = " ".join(s["arg"]) if isinstance(s["arg"], list) else s["arg"]
                st.markdown(f"{i}. `{s['tool']}` → {a}")
            b1, b2 = st.columns(2)
            go = b1.button("✅ Approve & chalao", type="primary", key="go")
            no = b2.button("❌ Reject", key="no")
        if no:
            ss.pending = None
            ss.msgs.append({"role": "assistant", "content": "Theek hai, plan cancel."})
            st.rerun()
        if go:
            run_plan(p)
            ss.pending = None
            st.rerun()

with tab_write:
    KIND_LABELS = {"🤖 Auto": "auto"}
    KIND_LABELS.update({writing.KINDS[k]["label"]: k for k in writing.KIND_ORDER})
    LANGS = {"Auto": "auto", "English": "en", "Roman Urdu": "roman", "Urdu": "urdu"}
    LANG_NAMES = {"en": "English", "roman": "Roman Urdu", "urdu": "Urdu"}

    mode = st.radio("Mode", ["✍️ Naya likho", "↩️ Reply do"], horizontal=True)
    c1, c2, c3 = st.columns(3)
    tone = c1.selectbox("Andaz", ["polite and short", "formal", "friendly", "professional", "detailed"])
    lang = LANGS[c2.selectbox("Zubaan", list(LANGS))]
    if mode.startswith("✍️"):
        kind = KIND_LABELS[c3.selectbox("Qism", list(KIND_LABELS))]
        prompt = st.text_area("Kya likhwana hai?", height=110,
                              placeholder="mail draft likho: university se transcript mangni hai")
        ready = prompt.strip()
        used_kind, used_lang = writing.resolve(prompt, kind, lang)
        make = lambda: writing.compose(prompt, kind, lang, tone, stream=True)
    else:
        if st.button("📋 Clipboard se message lo"):
            ss.msg_in = actions.get_clipboard()
        msg = st.text_area("Jis message ka reply dena hai", key="msg_in", height=130)
        hint = st.text_input("Reply mein kya kehna hai? (optional)",
                             placeholder="jaise: kal shaam 6 baje aa jaunga")
        ready = msg.strip()
        used_kind, used_lang = "whatsapp", writing.pick_lang("whatsapp", hint, lang, incoming=msg)
        make = lambda: writing.reply(msg, tone, lang, stream=True, instruction=hint)

    gen = st.button("⚡ Generate (dobara dabao to naya likhega)", type="primary", disabled=not ready)
    if ready:
        st.caption(f"Qism: {writing.KINDS[used_kind]['label']}  •  Zubaan: {LANG_NAMES[used_lang]}")

    draft_area = st.container()     # draft upar dikhega
    bar = st.container()            # buttons draft ke neeche, lekin pehle process honge
    act = None
    has_draft = bool(ss.draft_box.strip())
    with bar:
        r1 = st.columns(3)
        r2 = st.columns(3)
        if r1[0].button("✂️ Chhota karo", disabled=not has_draft, key="w_short"):
            act = "shorter"
        if r1[1].button("🎩 Zyada formal", disabled=not has_draft, key="w_formal"):
            act = "formal"
        if r1[2].button("😊 Dostana", disabled=not has_draft, key="w_friendly"):
            act = "friendly"
        if r2[0].button("🌐 Urdu mein", disabled=not has_draft, key="w_urdu"):
            act = "urdu"
        if r2[1].button("🔤 Roman Urdu mein", disabled=not has_draft, key="w_roman"):
            act = "roman"
        if r2[2].button("🇬🇧 English mein", disabled=not has_draft, key="w_english"):
            act = "english"

    job = None
    if gen:
        job = make
    elif act:
        job = lambda: writing.refine(ss.draft_box, act, stream=True)
    if job:
        with draft_area:
            slot = st.empty()
            try:
                with slot.container():
                    text = st.write_stream(job())
                ss.draft_box = text.strip()
                done = True
            except Exception as e:
                slot.empty()
                st.error(f"Jawab nahi aaya: {e}")
                done = False
        if done:
            st.rerun()

    with draft_area:
        st.text_area("Draft (edit kar sakte ho)", key="draft_box", height=260)
    has_draft = bool(ss.draft_box.strip())
    d1, d2 = st.columns(2)
    if d1.button("📝 Notepad mein paste", disabled=not has_draft):
        st.toast(actions.paste_text(ss.draft_box))
    if d2.button("📌 Jahan click karo wahan paste", disabled=not has_draft):
        st.info("4 second mein jahan paste karna hai wahan click karo...")
        st.toast(actions.paste_text(ss.draft_box, window=None))
    if has_draft:
        with st.expander("Copy ke liye"):
            st.code(ss.draft_box, language=None)

with tab_hist:
    runs = q("select id, goal, status, started from runs order by id desc limit 50")
    m1, m2, m3 = st.columns(3)
    m1.metric("Total runs", len(runs))
    m2.metric("Done", int((runs["status"] == "done").sum()) if len(runs) else 0)
    m3.metric("Failed", int((runs["status"] == "failed").sum()) if len(runs) else 0)
    if runs.empty:
        st.info("Abhi koi run nahi.")
    else:
        st.dataframe(runs, hide_index=True)
        rid = st.selectbox("Run chuno", runs["id"].tolist())
        st.dataframe(q("select idx, tool, arg, result, verified, ts from steps "
                       "where run_id=? order by idx, id", (int(rid),)), hide_index=True)
    with st.expander("Logs (aakhri 25 lines)"):
        if os.path.exists("logs.txt"):
            with open("logs.txt", encoding="utf-8") as f:
                st.code("".join(f.readlines()[-25:]), language="text")