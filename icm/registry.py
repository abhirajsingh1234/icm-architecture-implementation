import inspect
from typing import get_type_hints

_J = {str: "string", int: "integer", float: "number", bool: "boolean"}


class Tool:
    def __init__(self, fn, domain):
        self.fn, self.domain, self.name = fn, domain, fn.__name__
        hints, props, req = get_type_hints(fn), {}, []
        for n, p in inspect.signature(fn).parameters.items():
            props[n] = {"type": _J.get(hints.get(n, str), "string")}
            if p.default is p.empty:
                req.append(n)
        self.schema = {"type": "function", "function": {
            "name": self.name, "description": (fn.__doc__ or "").strip(),
            "parameters": {"type": "object", "properties": props, "required": req}}}


TOOLS: dict[str, Tool] = {}


def tool(domain):
    def deco(fn):
        TOOLS[fn.__name__] = Tool(fn, domain)
        return fn
    return deco


def domain_tools(domain):
    return [t for t in TOOLS.values() if t.domain == domain]


def call(name, args):
    return str(TOOLS[name].fn(**args))
