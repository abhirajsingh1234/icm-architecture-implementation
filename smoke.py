"""Offline checks (no API key): every tool runs, workflows advance, agent loop + metrics work."""
from langchain_core.messages import AIMessage

from icm import tools  # noqa: F401
from icm import workspace as ws
from icm.agent import Agent
from icm.evals import TASKS, summarize, run_eval
from icm.registry import TOOLS, call

ws.reset_sandbox()
SAMPLES = {
    "read_file": dict(path="readme.txt"), "write_file": dict(path="x.txt", content="hi"),
    "list_dir": {}, "search_files": dict(pattern="ICM"),
    "word_count": dict(text="a b c"), "regex_extract": dict(text="a1 b22", pattern=r"\d+"),
    "text_diff": dict(a="a\nb", b="a\nc"), "json_format": dict(text='{"a":1}'),
    "calculator": dict(expression="17*23+sqrt(144)"), "unit_convert": dict(value=5, from_unit="mi", to_unit="km"),
    "stats_describe": dict(numbers="1,2,3,4"), "base_convert": dict(number="255", from_base=10, to_base=16),
    "current_time": dict(tz="Asia/Kolkata"), "date_diff": dict(start="2026-03-01", end="2026-12-25"),
    "add_days": dict(date_str="2026-12-20", days=16), "tz_convert": dict(time_iso="2026-06-15T14:00", from_tz="America/New_York", to_tz="Asia/Kolkata"),
    "csv_describe": dict(path="sales.csv"), "csv_query": dict(path="sales.csv", sql="select region,sum(revenue) from t group by region order by 2 desc"),
    "csv_to_json": dict(path="sales.csv"), "sql_query": dict(sql="select count(*) from products where stock<10"),
    "hash_text": dict(text="hello"), "uuid_generate": {}, "base64_codec": dict(text="icm lab"), "password_generate": dict(length=20),
    "note_add": dict(text="buy milk"), "note_list": {}, "todo_add": dict(title="t1"), "todo_done": dict(id=1),
}
assert set(SAMPLES) == set(TOOLS), set(TOOLS) ^ set(SAMPLES)
for n, args in SAMPLES.items():
    print(f"{n:16} -> {call(n, args)[:70]!r}")
print(len(TOOLS), "tools OK")

print(ws.workflow_start("trip-planner")[:80])
for out in ["16", "2026-12-20 03:30 GMT", "ok"]:
    r = ws.workflow_step_done("trip-planner-001", out)
print("workflow end:", r)


class Scripted:
    def __init__(self, script):
        self.s, self.i = list(script), 0

    def bind_tools(self, t):
        return self

    def invoke(self, m):
        r = self.s[self.i]
        self.i += 1
        return r


def tc(_n, **args):
    return AIMessage(content="", tool_calls=[dict(name=_n, args=args, id=f"id{_n}")])


ws.reset_sandbox()
icm = Agent(Scripted([tc("calculator", expression="1+1"), tc("open_domain", name="math"),
                      tc("calculator", expression="17*23+sqrt(144)"), AIMessage(content="403")]), "icm").run("calc")
base = Agent(Scripted([tc("calculator", expression="17*23+sqrt(144)"), AIMessage(content="403")]), "baseline").run("calc")
print("ICM   :", {k: icm[k] for k in ("calls", "est_tokens", "max_bound", "errors", "opened")})
print("BASE  :", {k: base[k] for k in ("calls", "est_tokens", "max_bound", "errors", "opened")})
assert icm["errors"] == 1 and icm["answer"] == "403" and base["answer"] == "403"
print("smoke OK")
