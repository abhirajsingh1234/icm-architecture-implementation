import ast, base64, csv, difflib, hashlib, json, math, operator, re, secrets, sqlite3
import statistics, string, uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .registry import tool
from .workspace import SANDBOX


def _p(path):
    path = path.replace("\\", "/")
    if path.startswith("sandbox/"):
        path = path[8:]
    p = (SANDBOX / path).resolve()
    if SANDBOX.resolve() not in [p, *p.parents]:
        raise ValueError("path outside sandbox")
    return p


# ---------- files ----------
@tool("files")
def read_file(path: str) -> str:
    """Read a text file from the sandbox (first 4000 chars)."""
    return _p(path).read_text()[:4000]


@tool("files")
def write_file(path: str, content: str) -> str:
    """Write (overwrite) a text file in the sandbox."""
    p = _p(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return f"wrote {len(content)} chars to {path}"


@tool("files")
def list_dir(path: str = ".") -> str:
    """List entries of a sandbox folder."""
    return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in _p(path).iterdir()))


@tool("files")
def search_files(pattern: str, path: str = ".") -> str:
    """Case-insensitive regex search across sandbox text files; returns file:line:text."""
    out = []
    for f in sorted(_p(path).rglob("*")):
        if f.is_file() and f.suffix in {".txt", ".csv", ".md", ".json"}:
            for i, line in enumerate(f.read_text().splitlines(), 1):
                if re.search(pattern, line, re.I):
                    out.append(f"{f.relative_to(SANDBOX)}:{i}:{line}")
    return "\n".join(out[:20]) or "no matches"


# ---------- text ----------
@tool("text")
def word_count(text: str) -> str:
    """Count words, lines and characters in a string."""
    return f"words={len(text.split())} lines={len(text.splitlines())} chars={len(text)}"


@tool("text")
def regex_extract(text: str, pattern: str) -> str:
    """Return all regex matches in text, one per line."""
    return "\n".join(m if isinstance(m, str) else m[0] for m in re.findall(pattern, text)) or "no matches"


@tool("text")
def text_diff(a: str, b: str) -> str:
    """Unified line diff between two strings."""
    return "\n".join(difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="")) or "identical"


@tool("text")
def json_format(text: str) -> str:
    """Pretty-print a JSON string (2-space indent)."""
    return json.dumps(json.loads(text), indent=2)


# ---------- math ----------
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod, ast.USub: operator.neg}
_FN = {"sqrt": math.sqrt, "log": math.log, "abs": abs, "round": round}


def _ev(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
        return n.value
    if isinstance(n, ast.BinOp):
        return _OPS[type(n.op)](_ev(n.left), _ev(n.right))
    if isinstance(n, ast.UnaryOp):
        return _OPS[type(n.op)](_ev(n.operand))
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in _FN:
        return _FN[n.func.id](*[_ev(a) for a in n.args])
    raise ValueError("unsupported expression")


@tool("math")
def calculator(expression: str) -> str:
    """Evaluate one arithmetic expression (+ - * / ** %, sqrt, log, abs, round)."""
    return str(_ev(ast.parse(expression, mode="eval").body))


_U = {"m": 1, "km": 1000, "mi": 1609.344, "ft": 0.3048, "in": 0.0254, "cm": 0.01,
      "kg": 1, "g": 0.001, "lb": 0.45359237, "oz": 0.0283495231,
      "l": 1, "ml": 0.001, "gal": 3.785411784}


@tool("math")
def unit_convert(value: float, from_unit: str, to_unit: str) -> str:
    """Convert between units: m km mi ft in cm | kg g lb oz | c f k | l ml gal."""
    f, t = from_unit.lower(), to_unit.lower()
    if f in ("c", "f", "k"):
        c = value if f == "c" else (value - 32) * 5 / 9 if f == "f" else value - 273.15
        return str(round(c if t == "c" else c * 9 / 5 + 32 if t == "f" else c + 273.15, 4))
    return str(round(value * _U[f] / _U[t], 6))


@tool("math")
def stats_describe(numbers: str) -> str:
    """Mean, median, min, max, stdev of comma-separated numbers."""
    x = [float(v) for v in numbers.split(",")]
    sd = statistics.stdev(x) if len(x) > 1 else 0
    return f"n={len(x)} mean={statistics.mean(x):.4g} median={statistics.median(x):.4g} min={min(x)} max={max(x)} stdev={sd:.4g}"


@tool("math")
def base_convert(number: str, from_base: int, to_base: int) -> str:
    """Convert an integer (given as a string) between bases 2-36."""
    n, digits, out = int(number, from_base), string.digits + string.ascii_lowercase, ""
    while n:
        n, r = divmod(n, to_base)
        out = digits[r] + out
    return out or "0"


# ---------- datetime ----------
@tool("datetime")
def current_time(tz: str = "UTC") -> str:
    """Current date and time in an IANA timezone."""
    return datetime.now(ZoneInfo(tz)).strftime("%Y-%m-%d %H:%M %Z")


@tool("datetime")
def date_diff(start: str, end: str) -> str:
    """Days from start to end (YYYY-MM-DD)."""
    return str((date.fromisoformat(end) - date.fromisoformat(start)).days)


@tool("datetime")
def add_days(date_str: str, days: int) -> str:
    """Add (or subtract) days to a YYYY-MM-DD date."""
    return (date.fromisoformat(date_str) + timedelta(days=days)).isoformat()


@tool("datetime")
def tz_convert(time_iso: str, from_tz: str, to_tz: str) -> str:
    """Convert a local datetime (YYYY-MM-DDTHH:MM) between IANA timezones."""
    d = datetime.fromisoformat(time_iso).replace(tzinfo=ZoneInfo(from_tz))
    return d.astimezone(ZoneInfo(to_tz)).strftime("%Y-%m-%d %H:%M %Z")


# ---------- data ----------
def _rows(path):
    with open(_p(path), newline="") as f:
        return list(csv.DictReader(f))


def _num(v):
    try:
        return float(v)
    except ValueError:
        return None


@tool("data")
def csv_describe(path: str) -> str:
    """Row count, columns and sample row of a CSV file."""
    r = _rows(path)
    return f"rows={len(r)} columns={list(r[0].keys())} first={r[0]}"


@tool("data")
def csv_query(path: str, sql: str) -> str:
    """Run a SQLite SELECT against a CSV loaded as table t."""
    r = _rows(path)
    cols = list(r[0].keys())
    con = sqlite3.connect(":memory:")
    types = ["REAL" if all(_num(x[c]) is not None for x in r) else "TEXT" for c in cols]
    con.execute(f"create table t({','.join(f'{c} {t}' for c, t in zip(cols, types))})")
    con.executemany(f"insert into t values({','.join('?' * len(cols))})",
                    [[_num(x[c]) if t == "REAL" else x[c] for c, t in zip(cols, types)] for x in r])
    if not sql.strip().lower().startswith("select"):
        return "error: only SELECT allowed"
    cur = con.execute(sql)
    return "\n".join(" | ".join(str(v) for v in row) for row in cur.fetchall()) or "no rows"


@tool("data")
def csv_to_json(path: str) -> str:
    """Convert a CSV file to a JSON array string."""
    return json.dumps(_rows(path))[:4000]


@tool("data")
def sql_query(sql: str) -> str:
    """Read-only SELECT on the inventory DB: products(id,name,category,price,stock)."""
    if not sql.strip().lower().startswith("select"):
        return "error: only SELECT allowed"
    con = sqlite3.connect(f"file:{SANDBOX / 'inventory.db'}?mode=ro", uri=True)
    return "\n".join(" | ".join(str(v) for v in r) for r in con.execute(sql).fetchall()) or "no rows"


# ---------- security ----------
@tool("security")
def hash_text(text: str, algo: str = "sha256") -> str:
    """Hex digest of text (md5, sha1, sha256, sha512)."""
    return hashlib.new(algo, text.encode()).hexdigest()


@tool("security")
def uuid_generate() -> str:
    """Generate a random UUID4."""
    return str(uuid.uuid4())


@tool("security")
def base64_codec(text: str, mode: str = "encode") -> str:
    """Base64 encode or decode a string (mode: encode|decode)."""
    f = base64.b64encode if mode == "encode" else base64.b64decode
    return f(text.encode()).decode()


@tool("security")
def password_generate(length: int = 16) -> str:
    """Random password, 8-64 chars."""
    a = string.ascii_letters + string.digits + "!@#$%"
    return "".join(secrets.choice(a) for _ in range(max(8, min(64, length))))


# ---------- notes ----------
def _store():
    f = SANDBOX / "store.json"
    return f, (json.loads(f.read_text()) if f.exists() else {"notes": [], "todos": []})


@tool("notes")
def note_add(text: str) -> str:
    """Save a note."""
    f, s = _store()
    s["notes"].append(text)
    f.write_text(json.dumps(s))
    return f"note #{len(s['notes'])} saved"


@tool("notes")
def note_list() -> str:
    """List notes and to-dos with ids."""
    _, s = _store()
    n = [f"note {i}: {t}" for i, t in enumerate(s["notes"], 1)]
    t = [f"todo {i} [{'x' if d else ' '}]: {x}" for i, (x, d) in enumerate(s["todos"], 1)]
    return "\n".join(n + t) or "empty"


@tool("notes")
def todo_add(title: str) -> str:
    """Add a to-do item."""
    f, s = _store()
    s["todos"].append([title, False])
    f.write_text(json.dumps(s))
    return f"todo {len(s['todos'])} added"


@tool("notes")
def todo_done(id: int) -> str:
    """Mark a to-do done by its integer id."""
    f, s = _store()
    s["todos"][id - 1][1] = True
    f.write_text(json.dumps(s))
    return f"todo {id} done"
