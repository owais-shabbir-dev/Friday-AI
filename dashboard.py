import glob
import json
import os
import sqlite3
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Friday Dashboard", layout="wide")
st.title("Friday: Agent Dashboard")

def q(sql, params=()):
    if not os.path.exists("friday.db"):
        return pd.DataFrame()
    with sqlite3.connect("friday.db") as c:
        return pd.read_sql_query(sql, c, params=params)

if st.button("Refresh"):
    st.rerun()

runs = q("select id, goal, status, started from runs order by id desc")

# --- Summary ---
c1, c2, c3 = st.columns(3)
c1.metric("Total runs", len(runs))
c2.metric("Done", int((runs["status"] == "done").sum()) if len(runs) else 0)
c3.metric("Failed", int((runs["status"] == "failed").sum()) if len(runs) else 0)

left, right = st.columns([3, 2])

with left:
    st.subheader("Run history")
    if runs.empty:
        st.info("Abhi koi run nahi. main.py mein 'agent ...' command chalao.")
    else:
        st.dataframe(runs, use_container_width=True, hide_index=True)
        run_id = st.selectbox("Run chuno", runs["id"].tolist(),
                              format_func=lambda i: f"#{i}: " + runs.loc[runs['id'] == i, 'goal'].iloc[0])
        steps = q("select idx, tool, arg, result, verified, ts from steps "
                  "where run_id=? order by idx, id", (int(run_id),))
        st.subheader(f"Run #{run_id} ke steps")
        st.dataframe(steps, use_container_width=True, hide_index=True)

        plan = q("select plan from runs where id=?", (int(run_id),))
        if not plan.empty:
            with st.expander("Poora plan (JSON)"):
                st.json(json.loads(plan["plan"].iloc[0]))

with right:
    st.subheader("Latest screenshot")
    shots = sorted(glob.glob("screenshots/*.png"), key=os.path.getmtime, reverse=True)
    if shots:
        st.image(shots[0], caption=os.path.basename(shots[0]))
    else:
        st.info("Abhi koi screenshot nahi.")

    st.subheader("Logs (aakhri 25 lines)")
    if os.path.exists("logs.txt"):
        with open("logs.txt", encoding="utf-8") as f:
            st.code("".join(f.readlines()[-25:]), language="text")
    else:
        st.info("logs.txt abhi nahi bani.")