import shutil
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "workspace"
SANDBOX, RUNS = ROOT / "sandbox", ROOT / "runs"

SALES = """region,product,units,revenue
North,Widget,120,2400
South,Widget,80,1600
East,Gadget,60,3000
West,Gadget,95,4750
North,Gadget,40,2000
South,Gizmo,150,4500
East,Gizmo,70,2100
West,Widget,110,2200
North,Gizmo,30,900
South,Gadget,55,2750
East,Widget,90,1800
West,Gizmo,65,1950
"""
README = ("The ICM lab sandbox holds small sample files. Agents read them to practice "
          "tool use without touching real data. Every file here is safe to overwrite "
          "and is recreated before each evaluation run.")
CONTACTS = ("Asha Rao <asha.rao@example.com>\nBen Ito - ben.ito@example.org\n"
            "no email here\nCarla Diaz carla_d@example.net, backup c.diaz@example.net\n")
PRODUCTS = [(1, "Widget", "hardware", 20.0, 120), (2, "Gadget", "hardware", 50.0, 8),
            (3, "Gizmo", "hardware", 30.0, 150), (4, "Cable", "accessory", 5.0, 3),
            (5, "Charger", "accessory", 15.0, 40), (6, "Case", "accessory", 12.0, 9),
            (7, "Stand", "accessory", 25.0, 0), (8, "Hub", "hardware", 45.0, 22)]


def reset_sandbox():
    shutil.rmtree(SANDBOX, ignore_errors=True)
    shutil.rmtree(RUNS, ignore_errors=True)
    SANDBOX.mkdir(parents=True)
    RUNS.mkdir(parents=True)
    (SANDBOX / "sales.csv").write_text(SALES)
    (SANDBOX / "readme.txt").write_text(README)
    (SANDBOX / "contacts.txt").write_text(CONTACTS)
    con = sqlite3.connect(SANDBOX / "inventory.db")
    con.execute("create table products(id integer, name text, category text, price real, stock integer)")
    con.executemany("insert into products values (?,?,?,?,?)", PRODUCTS)
    con.commit()
    con.close()


def ensure_sandbox():
    if not (SANDBOX / "sales.csv").exists():
        reset_sandbox()
    RUNS.mkdir(exist_ok=True)


def _read(p):
    return Path(p).read_text().strip()


def entry_context():
    return _read(ROOT / "AGENTS.md") + "\n\n" + _read(ROOT / "catalog.md")


def domains():
    return sorted(p.name for p in (ROOT / "domains").iterdir() if p.is_dir())


def domain_context(name):
    return _read(ROOT / "domains" / name / "CONTEXT.md")


def all_contexts():
    return "\n\n".join(domain_context(d) for d in domains())


def all_workflows():
    out = []
    for w in sorted((ROOT / "workflows").iterdir()):
        out.append(_read(w / "WORKFLOW.md") + "\n" + "\n".join(
            f"- {s.stem}: {_read(s)}" for s in sorted(w.glob("[0-9]*.md"))))
    return "\n\n".join(out)


def _steps(wf):
    return sorted((ROOT / "workflows" / wf).glob("[0-9]*.md"))


def workflow_start(name):
    if not (ROOT / "workflows" / name).is_dir():
        return f"error: unknown workflow {name}"
    RUNS.mkdir(exist_ok=True)
    n = len(list(RUNS.glob(f"{name}-*"))) + 1
    run_id = f"{name}-{n:03d}"
    (RUNS / run_id).mkdir()
    first = _steps(name)[0]
    return (f"run_id: {run_id}\n{_read(ROOT / 'workflows' / name / 'WORKFLOW.md')}\n\n"
            f"STEP {first.stem}: {_read(first)}")


def workflow_step_done(run_id, output):
    if not output.strip():
        return "error: empty output; step not recorded"
    run = RUNS / run_id
    if not run.is_dir():
        return f"error: unknown run {run_id}"
    steps = _steps(run_id.rsplit("-", 1)[0])
    todo = [s for s in steps if not (run / f"out-{s.stem}.md").exists()]
    if not todo:
        return "COMPLETE"
    (run / f"out-{todo[0].stem}.md").write_text(output)
    (run / "status.md").write_text(f"done: {todo[0].stem}\n")
    if len(todo) == 1:
        return "COMPLETE: all steps done"
    nxt = todo[1]
    return f"Input from previous step:\n{output}\n\nSTEP {nxt.stem}: {_read(nxt)}"
