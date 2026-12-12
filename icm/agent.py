import json
import re

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from . import workspace as ws
from .log import RunLog
from .registry import TOOLS, call, domain_tools

S = {"type": "string"}


def _fn(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": req}}}


WF_TOOLS = [
    _fn("workflow_start", "Start a catalog workflow; returns run_id and step 1.", {"name": S}, ["name"]),
    _fn("workflow_step_done", "Record current step output; returns next step.", {"run_id": S, "output": S}, ["run_id", "output"]),
]
OPEN_TOOLS = [
    _fn("open_domain", "Load a domain's rules and tools.", {"name": S}, ["name"]),
    _fn("close_domain", "Unload a domain's rules and tools.", {"name": S}, ["name"]),
]


def text_of(c):
    return c if isinstance(c, str) else "".join(b.get("text", "") for b in c if isinstance(b, dict))


class Agent:
    """mode='icm': tiny entry context, domains loaded on demand.
       mode='baseline': every context and every tool loaded upfront."""

    def __init__(self, llm, mode="icm", max_steps=20, logging=True):
        self.llm, self.mode, self.max_steps, self.logging = llm, mode, max_steps, logging

    def _system(self):
        if self.mode == "icm":
            return ws.entry_context()
        return ("You are ONE agent with every tool available. Use the right tool; follow workflows "
                "step by step via workflow_start / workflow_step_done.\n\n" + ws._read(ws.ROOT / "catalog.md")
                + "\n\n" + ws.all_contexts() + "\n\nWorkflows:\n" + ws.all_workflows())

    def _entry_files(self):
        if self.mode == "icm":
            return ["AGENTS.md", "catalog.md"]
        return ["catalog.md"] + [f"domains/{d}/CONTEXT.md" for d in ws.domains()] + ["workflows/*/*.md (all)"]

    def _bound(self):
        if self.mode == "baseline":
            return [t.schema for t in TOOLS.values()] + WF_TOOLS
        sch = list(OPEN_TOOLS) + WF_TOOLS
        for d in sorted(self.opened):
            sch += [t.schema for t in domain_tools(d)]
        return sch

    def _md_files(self, name, args, out):
        if out.startswith("error"):
            return []
        if name == "open_domain":
            return [f"domains/{args['name']}/CONTEXT.md"]
        if name in ("workflow_start", "workflow_step_done"):
            wf = args["name"] if name == "workflow_start" else args["run_id"].rsplit("-", 1)[0]
            files = [f"workflows/{wf}/WORKFLOW.md"] if name == "workflow_start" else []
            return files + [f"workflows/{wf}/{s}.md" for s in re.findall(r"STEP (\S+?):", out)]
        return []

    def _exec(self, name, args):
        if name == "open_domain":
            d = args.get("name", "")
            if d not in ws.domains():
                return f"error: unknown domain {d}"
            self.opened.add(d)
            self.ever.add(d)
            return ws.domain_context(d) + "\n\nTools now available: " + ", ".join(t.name for t in domain_tools(d))
        if name == "close_domain":
            self.opened.discard(args.get("name", ""))
            return "closed"
        if name == "workflow_start":
            return ws.workflow_start(args["name"])
        if name == "workflow_step_done":
            return ws.workflow_step_done(args["run_id"], args["output"])
        if name not in TOOLS:
            return f"error: unknown tool {name}"
        if self.mode == "icm" and TOOLS[name].domain not in self.opened:
            return f"error: {name} unavailable; open_domain('{TOOLS[name].domain}') first"
        return call(name, args)

    def run(self, task):
        self.opened, self.ever = set(), set()
        log = RunLog(task, self.mode) if self.logging else None
        system = self._system()
        if log:
            log.md_read(self._entry_files(), "loaded at start")
        msgs = [HumanMessage(task)]
        st = dict(calls=0, in_tokens=0, est_tokens=0, max_bound=0, tools=[], answer="", errors=0)
        for _ in range(self.max_steps):
            bound = self._bound()
            st["max_bound"] = max(st["max_bound"], len(bound))
            est = (len(system) + len(json.dumps(bound)) + sum(len(str(m.content)) for m in msgs)) // 4
            st["est_tokens"] += est
            if log:
                log.llm_call([b["function"]["name"] for b in bound], est)
            resp = self.llm.bind_tools(bound).invoke([SystemMessage(system)] + msgs)
            st["calls"] += 1
            used = (getattr(resp, "usage_metadata", None) or {}).get("input_tokens", 0)
            st["in_tokens"] += used
            msgs.append(resp)
            if log:
                log.llm_reply(text_of(resp.content), resp.tool_calls, used)
            if not resp.tool_calls:
                st["answer"] = text_of(resp.content)
                break
            for tc in resp.tool_calls:
                st["tools"].append(tc["name"])
                try:
                    out = self._exec(tc["name"], tc["args"])
                except Exception as e:
                    out = f"error: {e}"
                if out.startswith("error"):
                    st["errors"] += 1
                if log:
                    files = self._md_files(tc["name"], tc["args"], out)
                    if files:
                        log.md_read(files, f"after {tc['name']}")
                    log.tool(tc["name"], tc["args"], out)
                msgs.append(ToolMessage(content=out, tool_call_id=tc["id"]))
        st["opened"] = sorted(self.ever)
        if log:
            log.end(st["answer"], st)
            st["log"] = str(log.path)
        return st