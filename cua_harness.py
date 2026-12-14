"""CodeUpdateArena harness: build a test program and run it with pytest in the `cua` conda env.

A program = item imports (keeps old_* aliases) + [update implementation + install onto the package] + solution + unit tests.
`install=False` runs the solution against the original library (used to check whether an item needs the update).
"""
import ast, json, os, re, subprocess, tempfile

DATA = os.path.join(os.path.dirname(__file__), "data", "codeupdatearena", "arena-ungrouped.jsonl")
PY = os.path.expanduser("~/anaconda3/envs/cua/bin/python")
SKIP_PKG = {"torch"}


def load(skip=SKIP_PKG):
    rows = [json.loads(l) for l in open(DATA)]
    return [r for r in rows if r["update"]["package"] not in skip]


def _defname(impl):
    for node in ast.parse(impl).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            return node.name
    return None


def install_code(u):
    name = _defname(u["implementation"])
    parent = u["api_path"].rsplit(".", 1)[0]
    return (u["implementation"] + "\n\n"
            "import importlib as _il\n"
            f"_p = '{parent}'.split('.')\n"
            "_obj = _il.import_module(_p[0])\n"
            "for _a in _p[1:]:\n"
            "    _obj = getattr(_obj, _a) if hasattr(_obj, _a) else _il.import_module('.'.join(_p[:_p.index(_a)+1]))\n"
            f"setattr(_obj, '{name}', {name})\n")


def build(item, solution, install=True):
    parts = [item["imports"]]
    if install:
        parts.append(install_code(item["update"]))
    parts += [solution, item["unit_tests"]]
    return "\n\n".join(parts)


def run(item, solution, install=True, timeout=60):
    """Return (n_pass, n_tests, status) where status is ok / error / timeout."""
    n_tests = len(re.findall(r"^def test_", item["unit_tests"], flags=re.M))
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "test_prog.py")
        open(f, "w").write(build(item, solution, install))
        try:
            p = subprocess.run([PY, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", f],
                               cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return 0, n_tests, "timeout"
        out = p.stdout + p.stderr
        m_pass = re.search(r"(\d+) passed", out)
        n_pass = int(m_pass.group(1)) if m_pass else 0
        status = "ok" if re.search(r"\d+ (passed|failed)", out) else "error"
        return n_pass, n_tests, status


def extract_code(text):
    """Last ```python block, else last ``` block, else the raw text."""
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text or "", flags=re.S)
    return blocks[-1] if blocks else (text or "")


if __name__ == "__main__":
    # Validate the harness with reference solutions: with the update installed, and without it.
    from concurrent.futures import ThreadPoolExecutor
    rows = load()
    def check(r):
        a = run(r, r["ref_solution"], install=True)
        b = run(r, r["ref_solution"], install=False)
        return dict(prog_syn_id=r["prog_syn_id"], update_id=r["update_id"], package=r["update"]["package"],
                    update_type=r["update"]["update_type"], with_update=a, without_update=b)
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(check, rows))
    json.dump(res, open(os.path.join(os.path.dirname(__file__), "data", "cua_ref_check.json"), "w"), indent=1)
    full = lambda t: t[2] == "ok" and t[0] == t[1] and t[1] > 0
    import collections
    c = collections.Counter((r["package"], full(r["with_update"]), full(r["without_update"])) for r in res)
    print("items", len(res))
    for k in sorted(c): print(k, c[k])
    print("ref passes with update:", sum(full(r["with_update"]) for r in res))
    print("ref passes with update AND fails without (update needed by the reference):",
          sum(full(r["with_update"]) and not full(r["without_update"]) for r in res))
