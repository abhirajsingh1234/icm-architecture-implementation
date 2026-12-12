import re
from datetime import datetime
from pathlib import Path

LOGS = Path(__file__).resolve().parent.parent / "logs"
CAP = 3000


def _cut(s):
    s = str(s)
    return s if len(s) <= CAP else s[:CAP] + f"\n... [{len(s) - CAP} more chars]"


class RunLog:
    """One markdown file per run in logs/: query, md files read, every LLM step, tool input/output."""

    def __init__(self, task, mode):
        LOGS.mkdir(exist_ok=True)
        slug = re.sub(r"\W+", "-", task.lower())[:30].strip("-")
        self.path = LOGS / f"{datetime.now():%Y%m%d-%H%M%S-%f}-{mode}-{slug}.md"
        self.step = 0
        self._w(f"# Run log\n- mode: {mode}\n- time: {datetime.now():%Y-%m-%d %H:%M:%S}\n\n## Input query\n{task}\n")

    def _w(self, s):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(s + "\n")

    def md_read(self, files, why):
        self._w(f"**MD files read ({why}):** " + ", ".join(f"`{f}`" for f in files) + "\n")

    def llm_call(self, bound_names, est_tokens):
        self.step += 1
        self._w(f"---\n## Step {self.step}\n- tools bound ({len(bound_names)}): {', '.join(bound_names)}\n- est prompt tokens: {est_tokens}")

    def llm_reply(self, text, tool_calls, input_tokens):
        if input_tokens:
            self._w(f"- real input tokens: {input_tokens}")
        if text.strip():
            self._w(f"- model said: {_cut(text)}")
        for tc in tool_calls:
            self._w(f"- model called: `{tc['name']}` args={tc['args']}")

    def tool(self, name, args, out):
        self._w(f"\n### Tool `{name}`\n- input: {args}\n- output:\n```\n{_cut(out)}\n```")

    def end(self, answer, st):
        self._w(f"---\n## Final answer\n{answer}\n\n## Totals\n- llm calls: {st['calls']}\n- est tokens: {st['est_tokens']}\n"
                f"- real input tokens: {st['in_tokens']}\n- max tools bound: {st['max_bound']}\n"
                f"- domains opened: {st['opened']}\n- tool errors: {st['errors']}")