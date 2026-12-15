"""Preliminary study on self-contained puzzles (Appendix F), summary of all cells (no API calls).
Per cell: unaided pass rate (samples 3-5 of M0 as the baseline), paired difference of each condition from it,
permutation p with Holm adjustment, and no-answer rate. Writes phase1_summary.md."""
import json
import os
import random
from collections import defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))

CONDS = ["M0", "P", "A_S", "A_M", "A_L", "X", "E_diag", "E_count", "V_opt", "V_valid", "V_both", "S", "P0", "B"]


def load(path, task, level, actor):
    out = {}
    for c in CONDS:
        f = os.path.join(path, f"{task}_L{level}_{actor}_{c}.jsonl")
        if os.path.exists(f):
            out[c] = [json.loads(l) for l in open(f)]
    return out


def per_item(rows, idxs=None):
    by = defaultdict(list)
    for r in rows:
        if idxs is None or r["idx"] in idxs:
            by[r["pid"]].append(r["correct"])
    return {k: sum(v) / len(v) for k, v in by.items()}


def perm_p(d, n=20000, seed=0):
    rng = random.Random(seed)
    obs = abs(sum(d) / len(d))
    if obs == 0:
        return 1.0
    c = 0
    for _ in range(n):
        s = sum(x if rng.random() < 0.5 else -x for x in d) / len(d)
        c += abs(s) >= obs - 1e-12
    return (c + 1) / (n + 1)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [None] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, (len(ps) - r) * ps[i])
        adj[i] = min(1.0, run)
    return adj


CELLS = []
for a, lab in [("actor_s", "Gemini 3.1 Flash-Lite")]:
    CELLS += [(lab, "runs_mem_power", "maze", 2, a), (lab, "runs_mem_crypt", "cryptarithm", 2, a),
              (lab, "runs_mem_cd", "countdown", 2, a)]
CELLS += [("Gemini 3.5 Flash", "runs_mem_wrap", "maze", 2, "actor_m"),
          ("Gemini 3.5 Flash", "runs_mem_crypt16", "cryptarithm", 2, "actor_m"),
          ("Gemini 3.5 Flash", "runs_mem_wrap", "countdown", 2, "actor_m"),
          ("Gemini 3.1 Pro", "runs_mem_strong", "maze", 3, "actor_l"),
          ("Gemini 3.1 Pro", "runs_mem_strong", "cryptarithm", 3, "actor_l"),
          ("Gemini 3.1 Pro", "runs_mem_wrap", "countdown", 3, "actor_l")]
for sz in ["1p7b", "4b", "8b", "14b"]:
    for think in ["", "_think"]:
        lab = f"Qwen3 {sz.replace('p', '.').upper()} thinking {'on' if think else 'off'}"
        CELLS.append((lab, "runs_mem_local_rescored", "maze", 2, f"local_{sz}{think}"))
        CELLS.append((lab, "runs_mem_local", "countdown", 2, f"local_{sz}{think}"))


def noans(rows):
    return sum(1 for r in rows if not r.get("has_answer", True)) / len(rows)


def analyse(lab, d, task, level, actor):
    data = load(os.path.join(ROOT, d), task, level, actor)
    if "M0" not in data:
        return None
    m0b = per_item(data["M0"], {3, 4, 5})
    items = sorted(m0b)
    n = len(items)
    out = dict(lab=lab, task=task, level=level, n=n, m0=sum(m0b.values()) / n, na0=noans(data["M0"]), rows=[])
    tmp = []
    for c in CONDS:
        if c == "M0" or c not in data:
            continue
        pi = per_item(data[c], {0, 1, 2})
        if len(pi) != n:
            continue
        df = [pi[p] - m0b[p] for p in items]
        tmp.append(dict(c=c, d=sum(df) / n, p=perm_p(df), na=noans(data[c])))
    adj = holm([t["p"] for t in tmp])
    for t, a in zip(tmp, adj):
        t["holm"] = a
        out["rows"].append(t)
    return out


def main():
    res = []
    for cell in CELLS:
        r = analyse(*cell)
        if r and r["rows"]:
            res.append(r)
    lines = ["| Model | Task | Unaided (no answer) | Condition: difference from unaided (Holm p, no-answer rate; * = Holm p < 0.05) |", "|---|---|---|---|"]
    for r in res:
        cs = []
        for t in r["rows"]:
            tag = "*" if t["holm"] < 0.05 else ""
            cs.append(f"{t['c']} {t['d']:+.3f}{tag} (p={t['holm']:.2f}, na={t['na']:.2f})")
        lines.append(f"| {r['lab']} | {r['task']} L{r['level']} | {r['m0']:.3f} ({r['na0']:.2f}) | " + "; ".join(cs) + " |")
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(ROOT, "phase1_summary.md"), "w").write(txt + "\n")


if __name__ == "__main__":
    main()
