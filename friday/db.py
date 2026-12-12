import json
import sqlite3
import time

DB = "friday.db"

def _conn():
    return sqlite3.connect(DB)

def init():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS runs(
            id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT, plan TEXT,
            status TEXT, started TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS steps(
            id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, idx INTEGER,
            tool TEXT, arg TEXT, result TEXT, verified TEXT, ts TEXT)""")

def start_run(goal, steps):
    with _conn() as c:
        cur = c.execute("INSERT INTO runs(goal, plan, status, started) VALUES(?,?,?,?)",
                        (goal, json.dumps(steps), "running", time.strftime("%Y-%m-%d %H:%M:%S")))
        return cur.lastrowid

def log_step(run_id, idx, tool, arg, result, verified):
    with _conn() as c:
        c.execute("INSERT INTO steps(run_id, idx, tool, arg, result, verified, ts) VALUES(?,?,?,?,?,?,?)",
                  (run_id, idx, tool, json.dumps(arg), str(result)[:300], str(verified),
                   time.strftime("%H:%M:%S")))

def finish_run(run_id, status):
    with _conn() as c:
        c.execute("UPDATE runs SET status=? WHERE id=?", (status, run_id))