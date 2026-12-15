"""CodeUpdateArena as a memory task: same conditions as the hidden-rule tasks.

Conditions: M0 (unaided), K_oracle (true update docs), K_vague (one-line vague note), K_wrong (docs of a sibling
update to the same function). Output runs_cua/<actor>_<cond>.jsonl, one row per item, with pass and
follows-wrong fields. k = 1 by default.
"""
import argparse, json, os, random, re
from concurrent.futures import ThreadPoolExecutor

from llm import chat_many
from run_mem import HEADS
import cua_harness as H

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = os.environ.get("RUNS_DIR", os.path.join(ROOT, "runs_cua"))
HEADS = {k: v.replace("this type of puzzle", "this library") for k, v in HEADS.items()}


# generic advice for the coding task: the puzzle version (12 task-agnostic bullets) with the domain words changed
GENERIC = """Notes for solving programming problems:
- Read the problem statement carefully and restate to yourself what is being asked before writing any code.
- Identify the inputs, the expected outputs, and any constraints, and keep track of them as you work.
- Break the problem into smaller steps and implement them one at a time rather than writing everything at once.
- Keep intermediate results in clearly named variables, and avoid skipping steps even when they look obvious.
- If you notice a contradiction or something that does not fit, go back and re-examine your earlier steps.
- Before you commit to a final solution, check it against every condition in the problem statement.
- Make sure the final code follows the exact signature requested, and place it inside one code block.
- Stay patient and systematic: careful and methodical work is more reliable than quick guesses.
- When a problem has several parts, make sure you handle every part and do not stop after the first one.
- Keep your code organized and easy to follow, so that mistakes are easier to spot when you review it.
- If one approach is not working, step back and try a different angle instead of repeating the same attempt.
- Do not rush the final step: correct logic with the wrong signature, or with a small slip, still counts as a mistake."""


def note(u):
    return f"Update to `{u['api_path']}`.\nNew signature: {u['signature']}\n{u['docstring']}"


def vague(u):
    return f"`{u['api_path']}` was changed in a recent release; its behaviour may differ from the version you know."


def task_text(r):
    return (f"Write a Python function for the following task.\n\nScenario: {r['scenario']}\n\n"
            f"Problem: {r['problem']}\n\nYour solution should use `{r['update']['api_path']}`. "
            f"Use this signature:\n{r['solution_signature']}\n\n"
            "Return the complete function, with any imports it needs, in one ```python code block.")


IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


ORIG = json.load(open(os.path.join(ROOT, "data", "cua_orig_sigs.json")))   # original parameter names (inspect)


def _sig(sig):
    s = re.sub(r"^\s*def\s+", "", sig.strip())
    name = re.match(r"([\w\.]+)", s).group(1).split(".")[-1]
    return name, set(re.findall(r"[(,]\s*\*{0,2}\s*([A-Za-z_]\w*)", s.split("->")[0])) - {"self"}


def distinctive(sib, true_u, r):
    """Names only the wrong (sibling) note introduces: its new parameter names, or its new function name, that are
    absent from the true signature and from the original function's signature."""
    tn, tp = _sig(true_u["signature"])
    sn, sp = _sig(sib["signature"])
    orig = set(ORIG.get(true_u["api_path"]) or [])
    d = sp - tp - orig
    if sn != tn and sn != true_u["api_path"].split(".")[-1]:
        d.add(sn)
    return sorted(d)


def follows(code, names):
    """The code passes one of the names as a keyword argument or calls it as a function/attribute."""
    return any(re.search(rf"\b{re.escape(t)}\s*=(?!=)|\.{re.escape(t)}\s*\(|\b{re.escape(t)}\s*\(", code) for t in names)


def eligible():
    """All items whose reference passes with the update and fails without it and whose function has a sibling
    update; each item gets a fixed sibling (seeded by its id)."""
    ref = {x["prog_syn_id"]: x for x in json.load(open(os.path.join(ROOT, "data", "cua_ref_check.json")))}
    full = lambda t: t[2] == "ok" and t[0] == t[1] and t[1] > 0
    rows = H.load()
    by_fn = {}
    for r in rows:
        by_fn.setdefault(r["update"]["api_path"], {})[r["update_id"]] = r["update"]
    out = [r for r in rows if full(ref[r["prog_syn_id"]]["with_update"]) and not full(ref[r["prog_syn_id"]]["without_update"])
           and len(by_fn[r["update"]["api_path"]]) >= 2]
    for r in out:
        sibs = sorted(k for k in by_fn[r["update"]["api_path"]] if k != r["update_id"])
        r["_sibling"] = by_fn[r["update"]["api_path"]][random.Random(r["prog_syn_id"]).choice(sibs)]
    return out


def from_ids(path):
    ids = json.load(open(path))
    pool = {r["prog_syn_id"]: r for r in eligible()}
    return [pool[i] for i in ids]


def select(n, seed=0):
    """Items whose reference passes with the update and fails without it and whose function has a sibling update;
    one item per update, spread across packages."""
    ref = {x["prog_syn_id"]: x for x in json.load(open(os.path.join(ROOT, "data", "cua_ref_check.json")))}
    full = lambda t: t[2] == "ok" and t[0] == t[1] and t[1] > 0
    rows = H.load()
    by_fn = {}
    for r in rows:
        by_fn.setdefault(r["update"]["api_path"], {})[r["update_id"]] = r["update"]
    ok = [r for r in rows if full(ref[r["prog_syn_id"]]["with_update"]) and not full(ref[r["prog_syn_id"]]["without_update"])
          and len(by_fn[r["update"]["api_path"]]) >= 2]
    rnd = random.Random(seed)
    rnd.shuffle(ok)
    seen, out = set(), []
    pk = {}
    for r in ok:            # round-robin over packages, one item per update
        pk.setdefault(r["update"]["package"], []).append(r)
    while len(out) < n and any(pk.values()):
        for p in sorted(pk):
            while pk[p]:
                r = pk[p].pop()
                if r["update_id"] not in seen:
                    seen.add(r["update_id"]); out.append(r); break
            if len(out) >= n:
                break
    for r in out:           # fixed sibling per item
        sibs = sorted(k for k in by_fn[r["update"]["api_path"]] if k != r["update_id"])
        r["_sibling"] = by_fn[r["update"]["api_path"]][rnd.choice(sibs)]
    return out


def prompt(r, cond, head):
    body = task_text(r)
    mem = {"K_oracle": note(r["update"]), "K_vague": vague(r["update"]), "K_wrong": note(r["_sibling"]), "P": GENERIC}.get(cond)
    if cond == "K_prompt":
        return body.replace("\n\nYour solution should use", "\n\n" + note(r["update"]) + "\n\nYour solution should use")
    return (HEADS[head] + mem + "\n\n" + body) if mem else body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--actor", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--conds", default="M0,K_oracle,K_wrong")
    ap.add_argument("--head", default="default")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--pool", choices=["spread", "all", "ids"], default="spread")
    ap.add_argument("--ids", default=None, help="JSON list of prog_syn_id (with --pool ids)")
    ap.add_argument("--tag", default="", help="suffix for output file names")
    ap.add_argument("--idx", type=int, default=0,
                    help="sample index; the main run uses 1 so that M0 is a fresh sample, not the one used to screen items")
    ap.add_argument("--no-grade", action="store_true", help="generate only (e.g. on the cluster); grade later with cua_regrade.py")
    a = ap.parse_args()
    items = {"spread": lambda: select(a.n), "all": eligible, "ids": lambda: from_ids(a.ids)}[a.pool]()
    print(f"{a.actor}: {len(items)} items, pool={a.pool}", flush=True)
    os.makedirs(RUNS, exist_ok=True)
    conds = a.conds.split(",")
    # one batch for all conditions, so a local GPU server stays busy (no idle tail between conditions)
    jobs = [dict(model_key=a.actor, messages=[{"role": "user", "content": prompt(r, cond, a.head)}],
                 temperature=0.7, max_tokens=a.max_tokens, idx=a.idx) for cond in conds for r in items]
    outs = chat_many(jobs)
    for ci, cond in enumerate(conds):
        part = outs[ci * len(items):(ci + 1) * len(items)]
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(lambda pair: grade_row(pair[0], pair[1], cond, a.actor, run_tests=not a.no_grade),
                              zip(items, part)))
        f = os.path.join(RUNS, f"{a.actor}_{a.head}_{cond}{a.tag}.jsonl")
        with open(f, "w") as fh:
            for x in res:
                fh.write(json.dumps(x) + "\n")
        report(cond, res)


def grade_row(r, o, cond, actor, run_tests=True):
    code = H.extract_code(o.get("text", ""))
    np_, nt, st = H.run(r, code, install=True) if run_tests else (None, None, "ungraded")
    dist = distinctive(r["_sibling"], r["update"], r)
    used = [t for t in dist if follows(code, [t])]
    return dict(cond=cond, actor=actor, prog_syn_id=r["prog_syn_id"], update_id=r["update_id"],
                package=r["update"]["package"], update_type=r["update"]["update_type"],
                sibling_id=r["_sibling"]["update_id"], n_pass=np_, n_tests=nt, status=st,
                correct=(st == "ok" and np_ == nt and nt > 0), has_code=bool(code.strip()),
                distinctive=dist, used_distinctive=used, in_tok=o.get("in_tok"), out_tok=o.get("out_tok"),
                text=o.get("text", ""))


def report(cond, res):
    acc = sum(x["correct"] for x in res) / len(res)
    cov = [x for x in res if x["distinctive"]]
    fw = sum(bool(x["used_distinctive"]) for x in cov) / max(1, len(cov))
    print(f"  {cond:9s} pass@1={acc:.3f}  n={len(res)}  uses-sibling-identifier={fw:.2f} (on {len(cov)} items)  "
          f"tokens in={sum(x['in_tok'] or 0 for x in res)} out={sum(x['out_tok'] or 0 for x in res)}", flush=True)

if __name__ == "__main__":
    main()
