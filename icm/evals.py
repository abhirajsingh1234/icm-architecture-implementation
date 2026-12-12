import csv
import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from typing import Callable

from . import workspace as ws
from .agent import Agent


@dataclass
class Task:
    id: str
    prompt: str
    check: Callable[[str], bool]
    domains: int = 1  # expected number of domains (0 = none)


def _store():
    f = ws.SANDBOX / "store.json"
    return json.loads(f.read_text()) if f.exists() else {"notes": [], "todos": []}


def _region_totals():
    t = {}
    for r in csv.DictReader(open(ws.SANDBOX / "sales.csv")):
        t[r["region"]] = t.get(r["region"], 0) + float(r["revenue"])
    return t


def _low_stock():
    return sqlite3.connect(ws.SANDBOX / "inventory.db").execute(
        "select count(*) from products where stock<10").fetchone()[0]


def _words():
    return len((ws.SANDBOX / "readme.txt").read_text().split())


TASKS = [
    Task("calc", "What is (17*23)+sqrt(144)?", lambda a: "403" in a),
    Task("units", "Convert 5 miles to kilometers.", lambda a: "8.04" in a or "8.05" in a),
    Task("hash", "SHA256 of the text 'hello'?", lambda a: hashlib.sha256(b"hello").hexdigest() in a),
    Task("days", "How many days between 2026-03-01 and 2026-12-25?", lambda a: "299" in a),
    Task("wordcount", "How many words are in readme.txt?", lambda a: str(_words()) in a, 2),
    Task("topregion", "Which region has the highest total revenue in sales.csv, and how much?",
         lambda a: "west" in a.lower() and ("8900" in a or "8,900" in a)),
    Task("note", "Save a note 'buy milk', then show me all my notes.",
         lambda a: any("buy milk" in n for n in _store()["notes"])),
    Task("lowstock", "In the inventory database, how many products have stock below 10?",
         lambda a: str(_low_stock()) in a),
    Task("tz", "What is 2026-06-15 14:00 New York time in Asia/Kolkata?", lambda a: "23:30" in a),
    Task("b64", "Base64-encode 'icm lab'.", lambda a: "aWNtIGxhYg==" in a),
    Task("emails", "Extract every email address from contacts.txt.",
         lambda a: all(e in a for e in ["asha.rao@example.com", "ben.ito@example.org", "carla_d@example.net", "c.diaz@example.net"]), 3),
    Task("ids", "Generate a UUID, md5-hash it, and save both (one per line) to ids.txt.",
         lambda a: (ws.SANDBOX / "ids.txt").exists()
         and re.search(r"[0-9a-f]{32}", (ws.SANDBOX / "ids.txt").read_text()) is not None
         and re.search(r"[0-9a-f-]{36}", (ws.SANDBOX / "ids.txt").read_text()) is not None, 2),
    Task("wf_sales", "Run the sales-report workflow.",
         lambda a: (ws.SANDBOX / "report.md").exists() and "West" in (ws.SANDBOX / "report.md").read_text()
         and (ws.SANDBOX / "report.md").read_text().startswith("# Sales Report"), 3),
    Task("wf_secure", "Run the secure-note workflow.",
         lambda a: any(re.search(r"[0-9a-f]{64}", n) for n in _store()["notes"]), 2),
    Task("wf_trip", "Run the trip-planner workflow.",
         lambda a: len(_store()["todos"]) >= 2 and "16" in " ".join(t[0] for t in _store()["todos"]), 2),
    Task("nochat", "What is the capital of France?", lambda a: "paris" in a.lower(), 0),
]


def run_eval(llm, modes=("icm", "baseline"), tasks=None, log=print):
    rows = []
    for mode in modes:
        for t in (tasks or TASKS):
            ws.reset_sandbox()
            try:
                st = Agent(llm, mode).run(t.prompt)
                ok = bool(t.check(st["answer"]))
            except Exception as e:
                st, ok = dict(calls=0, in_tokens=0, est_tokens=0, max_bound=0, errors=1, opened=[], tools=[], answer=str(e)), False
            rows.append(dict(task=t.id, mode=mode, ok=ok, calls=st["calls"],
                             tokens=st["in_tokens"] or st["est_tokens"], bound=st["max_bound"],
                             errors=st["errors"], opened=",".join(st["opened"]), tools=len(st["tools"])))
            log(f"{mode:8} {t.id:10} {'PASS' if ok else 'FAIL'} calls={st['calls']:2} tok={rows[-1]['tokens']:7} bound={st['max_bound']:2} err={st['errors']} open=[{rows[-1]['opened']}]")
    return rows


def summarize(rows):
    out = []
    for mode in sorted({r["mode"] for r in rows}):
        r = [x for x in rows if x["mode"] == mode]
        n = len(r)
        out.append(f"{mode:8} pass={sum(x['ok'] for x in r)}/{n}  avg_input_tokens={sum(x['tokens'] for x in r)//n}  "
                   f"avg_calls={sum(x['calls'] for x in r)/n:.1f}  avg_tools_bound={sum(x['bound'] for x in r)/n:.1f}  "
                   f"tool_errors={sum(x['errors'] for x in r)}")
    return "\n".join(out)
