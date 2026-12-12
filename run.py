"""python run.py ask "task" [--mode icm|baseline]
   python run.py eval [--mode both|icm|baseline] [--only id,id]
   python run.py tools"""
import argparse
import json
import os

from icm import tools  # noqa: F401  (registers tools)
from icm import workspace as ws
from icm.agent import Agent
from icm.evals import TASKS, run_eval, summarize
from icm.registry import TOOLS


def make_llm():
    from langchain.chat_models import init_chat_model
    return init_chat_model(os.getenv("MODEL", "anthropic:claude-sonnet-5-5"), temperature=0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ask", "eval", "tools"])
    ap.add_argument("task", nargs="?")
    ap.add_argument("--mode", default="icm")
    ap.add_argument("--only")
    a = ap.parse_args()
    ws.ensure_sandbox()
    if a.cmd == "tools":
        for t in TOOLS.values():
            print(f"{t.domain:9} {t.name}")
        print(len(TOOLS), "tools")
    elif a.cmd == "ask":
        st = Agent(make_llm(), a.mode).run(a.task)
        print(st["answer"], "\n--", {k: st[k] for k in ("calls", "in_tokens", "est_tokens", "max_bound", "opened", "tools")})
    else:
        tasks = [t for t in TASKS if not a.only or t.id in a.only.split(",")]
        modes = ("icm", "baseline") if a.mode == "both" else (a.mode,)
        rows = run_eval(make_llm(), modes, tasks)
        print("\n" + summarize(rows))
        json.dump(rows, open("results.json", "w"), indent=2)
