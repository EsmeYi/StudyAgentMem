"""Single source of per-item results for the paper (all three families, every task).

item(task, actor, cond, metric, head) -> {item_id: value} (mean over samples when an item has several).
  task: maze_torus | maze_torus_u | countdown_at | countdown_at_u | code_nec | code_unn | alf_S0 | alf_S1
  metric: "acc" (pass@1 / success) or "follow" (answer agrees with the wrong note; hidden-rule necessary items and code)
CIs: paired bootstrap over items (5,000 resamples); for code, cluster bootstrap over updates.
"""
import json, os, re
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
B = 5000
G, P, Q = "Gemini", "GPT-5.6", "Qwen3"

# (family, tier 0/1/2, thinking step 0 = lowest, label, actor key). Thinking step 0 is the default configuration.
CONFIGS = [
    (G, 0, 0, "Flash-Lite", "actor_s"), (G, 1, 0, "Flash", "actor_m"), (G, 2, 0, "Pro", "actor_l"),
    (G, 0, 1, "Flash-Lite LOW", "actor_s_low"), (G, 0, 2, "Flash-Lite MEDIUM", "actor_s_med"), (G, 0, 3, "Flash-Lite HIGH", "actor_s_hi"),
    (P, 0, 0, "luna", "gpt_luna"), (P, 1, 0, "terra", "gpt_terra"), (P, 2, 0, "sol", "gpt_sol"),
    (P, 0, 1, "luna high", "gpt_luna_hi"), (P, 1, 1, "terra high", "gpt_terra_hi"), (P, 2, 1, "sol high", "gpt_sol_hi"),
    (Q, 0, 0, "4B", "local_4b"), (Q, 1, 0, "8B", "local_8b"), (Q, 2, 0, "14B", "local_14b"),
    (Q, 0, 1, "4B think", "local_4b_think"), (Q, 1, 1, "8B think", "local_8b_think"), (Q, 2, 1, "14B think", "local_14b_think"),
]
DEFAULT9 = [c for c in CONFIGS if c[2] == 0]
ALF_ACTOR = {"actor_s": "s_weak", "actor_m": "s_mid", "actor_l": "s_strong", "gpt_luna": "gpt_luna", "gpt_terra": "gpt_terra", "gpt_sol": "gpt_sol"}
ALF_COND = {"M0": "none", "K_oracle": "pb", "K_vague": "vague", "K_wrong": "pb_syntaxwrong", "P": "generic", "K_wrong_type": "pb_wrong"}

DIRS = {"default": ["runs_mem_inject", "runs_mem_inject_u", "runs_mem_inject_think", "runs_mem_inject_qwen", "runs_mem_inject_gpt",
                    "runs_mem_inject_m12", "runs_mem_inject_gpt_m12", "runs_mem_inject_ind", "runs_mem_inject_gpt_ind"],
        "none": ["runs_mem_inject_head_none", "runs_mem_qwen_head_none", "runs_mem_inject_gpt_head_none"],
        "strong": ["runs_mem_inject_head_strong", "runs_mem_qwen_head_strong", "runs_mem_inject_gpt_head_strong"]}


def path(task, actor, cond, head="default"):
    if task.startswith("code_"):
        p = f"{ROOT}/runs_cua/{actor}_default_{cond}_{task[5:]}.jsonl"
        return p if os.path.exists(p) else None
    if task.startswith("alf_"):
        if actor not in ALF_ACTOR or cond not in ALF_COND: return None
        p = f"{ROOT}/runs_alfworld/{ALF_ACTOR[actor]}_{task[4:]}_{ALF_COND[cond]}.jsonl"
        return p if os.path.exists(p) else None
    hits = [f"{ROOT}/{d}/{task}_L2_{actor}_{cond}.jsonl" for d in DIRS[head]]
    hits = [h for h in hits if os.path.exists(h)]
    assert len(hits) <= 1, hits
    return hits[0] if hits else None


@lru_cache(None)
def _inject(task):
    from inject_tasks import make_inject
    return make_inject(task, 2, 100, 3002)[1]


def _ans(t):
    from reasoning_gym.utils import extract_answer
    x = extract_answer(t)
    if x is None:
        b = re.findall(r"\\boxed\{([^{}]*)\}", t); x = b[-1] if b else None
    return x


def _follow_hidden(task, r, second=False):
    """Agreement with the wrong rule: 1 if the answer is what the wrong rule gives.
    second=False: first wrong rule (Maze: diagonal moves; Countdown: AT_WRONG).
    second=True: second wrong rule (Maze: two steps per wrap; Countdown: a@b = ab - b)."""
    from inject_tasks import eval_expr, AT_WRONG, AT_WRONG2
    e = _inject(task)[r["pid"]]; x = _ans(r["text"])
    if task.startswith("maze"):
        md = e["metadata"]; key = "wrap2" if second else "diag"
        if md[key] == md["torus"]: return None
        try: return float(x is not None and int(str(x).strip()) == md[key])
        except Exception: return 0.0
    try:
        v, u = eval_expr(str(x)); have = Counter(e["metadata"]["numbers"])
        return float("@" in str(x) and all(u[k] <= have[k] for k in u) and eval_expr(str(x), AT_WRONG2 if second else AT_WRONG)[0] == Fraction(e["answer"]))
    except Exception: return 0.0


@lru_cache(None)
def item(task, actor, cond, metric="acc", head="default"):
    p = path(task, actor, cond, head)
    if p is None: return None
    by = defaultdict(list)
    for l in open(p):
        r = json.loads(l)
        if task.startswith("code_"):
            k = r["prog_syn_id"]; v = float(r["correct"]) if metric == "acc" else float(bool(r["used_distinctive"]))
        elif task.startswith("alf_"):
            k = r["game"]
            if metric == "acc": v = float(r["won"])
            else:   # share of placement / pick-up actions written in the wrong syntax
                n = len(r["hist"]); v = sum(a.startswith("put ") or a.startswith("pick up") for a, _ in r["hist"]) / max(1, n)
        else:
            k = r["pid"]; v = float(r["correct"]) if metric == "acc" else _follow_hidden(task, r, metric == "follow2")
        if v is not None: by[k].append(v)
    return {k: float(np.mean(v)) for k, v in by.items()}


@lru_cache(None)
def clusters(task):
    if not task.startswith("code_"): return None
    out = {}
    for f in os.listdir(f"{ROOT}/runs_cua"):
        if f.endswith(f"_{task[5:]}.jsonl"):
            for l in open(f"{ROOT}/runs_cua/{f}"):
                r = json.loads(l); out[r["prog_syn_id"]] = r["update_id"]
            break
    return out


def boot(vals, task=None, seed=0):
    """vals: {item: value}. Returns (mean, lo, hi); cluster bootstrap for code."""
    rng = np.random.default_rng(seed)
    ks = sorted(vals); x = np.array([vals[k] for k in ks])
    cl = clusters(task) if task else None
    if cl:
        groups = defaultdict(list)
        for i, k in enumerate(ks): groups[cl[k]].append(i)
        g = list(groups.values()); s = np.array([x[ix].sum() for ix in g]); n = np.array([len(ix) for ix in g])
        bs = []
        for _ in range(B):
            sel = rng.integers(0, len(g), len(g)); bs.append(s[sel].sum() / n[sel].sum())
    else:
        idx = rng.integers(0, len(x), (B, len(x))); bs = x[idx].mean(1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(x.mean()), float(lo), float(hi)


def diff(a, b):
    """paired difference a - b on common items."""
    if a is None or b is None: return None
    ks = set(a) & set(b)
    return {k: a[k] - b[k] for k in ks}


def label(c):
    fam, tier, th, lab, actor = c
    return f"{fam} {lab}"
