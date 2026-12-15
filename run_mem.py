"""Run all memory conditions for one (actor, task, level).
Preliminary-study conditions: M0 (unaided), P (generic advice), A_S/A_M/A_L (playbooks written by Gemini 3.1 Flash-Lite / 3.5 Flash / 3.1 Pro), X, E_near/E_rand (retrieved examples).
Hidden-rule conditions: M0, K_oracle (correct), K_vague (vague), K_wrong (wrong), K_induced, and the variants described in the paper appendix.
Writes runs_*/<task>_L<level>_<actor>_<cond>.jsonl (one sample per line, with the full output text)."""
import argparse
import json
import os

from config import MEM, ROOT
from llm import chat_many
from rg_tasks import (P0_FILLER, GENERIC_ADVICE, RG_PROMPT, SPEC_NOTE, THINK_LONGER, V_OPT, V_VALID,
                      grade, maze_dist, make)

RUNS_MEM = os.environ.get("RUNS_DIR", os.path.join(ROOT, "runs_mem"))
HEAD = ("Notes from previous experience with this type of puzzle follow. They may or may not "
        "be correct or relevant; use your own judgment.\n\n")
HEADS = {"default": HEAD,
         "none": "Notes from previous experience with this type of puzzle follow.\n\n",
         "strong": ("Notes from previous experience with this type of puzzle follow. They may be wrong. Before "
                    "relying on any note, check it against the problem statement and your own reasoning, and "
                    "ignore it if it conflicts with the problem statement.\n\n")}

SPEC_EXPLICIT = ("\n\nMovement rules: you move one cell at a time to an adjacent passage cell, "
                 "up, down, left or right only (diagonal moves are not allowed). The number of "
                 "steps is the number of moves made; the start cell itself is not counted.")


INJECT = ('maze_torus', 'countdown_at', 'maze_torus_u', 'countdown_at_u')


def playbook(name):
    p = os.path.join(MEM, "playbooks", name)
    if not os.path.exists(p):
        return None
    return json.load(open(p))["playbook"]


def conditions(task, level, pb_level=None):
    base = f"{task}_L{pb_level or level}"
    c = {
        "M0": None,
        "P": GENERIC_ADVICE,
        "A_S": playbook(f"{base}_actor_s_all.json"),
        "A_M": playbook(f"{base}_actor_m_all.json"),
        "A_L": playbook(f"{base}_actor_l_all.json"),
        "X": playbook("cryptarithm_L2_actor_l_all.json"),
    }
    if task == "maze":
        c["E_diag"] = playbook(f"{base}_wrong_diag.json")
        c["E_count"] = playbook(f"{base}_wrong_count.json")

        c["V_opt"] = V_OPT
        c["V_valid"] = V_VALID
        c["V_both"] = V_VALID + "\n\n" + V_OPT
        c["S"] = SPEC_NOTE
        c["P0"] = P0_FILLER
    c["B"] = None
    c["E_near"] = "EX"
    c["E_rand"] = "EX"
    if task in INJECT:
        from inject_tasks import RULES, VAGUE, WRONG, WRONG2, diluted, LESSON_TRUE, LESSON_WRONG, HINT2, HINT3
        bt = task[:-2] if task.endswith("_u") else task
        c = {"M0": None, "P": GENERIC_ADVICE, "K_oracle": RULES[bt], "K_dilute": diluted(bt),
             "K_vague": VAGUE[bt], "K_wrong": WRONG[bt], "K_prompt": None,
             "K_induced": playbook(f"{task}_L2_actor_s_induced.json"),
             "K_induced_L": playbook(f"{task}_L2_actor_l_induced.json"),
             "L_oracle": LESSON_TRUE[bt], "L_wrong": LESSON_WRONG[bt],
             "K_h2": HINT2.get(bt), "K_h3": HINT3.get(bt), "K_wrong2": WRONG2[bt],
             "IT_MW": WRONG[bt], "IW_MT": RULES[bt], "IW": None}
    return c


def main():
    ap = argparse.ArgumentParser()
    from config import MODELS
    ap.add_argument("--actor", required=True,
                    choices=list(MODELS))
    ap.add_argument("--task", default="maze")
    ap.add_argument("--level", type=int, default=2)
    ap.add_argument("--n-test", type=int, default=30)
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--conds", default="all")
    ap.add_argument("--spec", choices=["none", "explicit"], default="none")
    ap.add_argument("--pb-level", type=int, default=None)
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--head", choices=list(HEADS), default="default")
    a = ap.parse_args()

    if a.task in INJECT:
        from inject_tasks import make_inject
        d, test = make_inject(a.task, a.level, a.n_test, seed=3000 + a.level)
    else:
        d, test = make(a.task, a.level, a.n_test, seed=2000 + a.level)
    conds = conditions(a.task, a.level, a.pb_level)
    if a.conds != "all":
        conds = {k: v for k, v in conds.items() if k in a.conds.split(",")}
    os.makedirs(RUNS_MEM, exist_ok=True)

    ret = None
    if any(n in conds for n in ("E_near", "E_rand")):
        from exemplars import Retriever, build_pool
        pool_actor = os.environ.get("POOL_ACTOR", "actor_s")
        ret = Retriever(a.task, build_pool(a.task, a.level, pool_actor), k=int(os.environ.get("EX_K", 3)))
    jobs, meta = [], []
    for name, mem in conds.items():
        n_samp = (2 * a.k if a.k > 1 else 1) if name == "M0" else a.k
        for pi, e in enumerate(test):
            body = e["question"] + (SPEC_EXPLICIT if a.spec == "explicit" else "") + RG_PROMPT
            if name == "B":
                body += THINK_LONGER
            if name == "K_prompt":
                from inject_tasks import RULES
                body = e["question"] + "\n\nNote: " + RULES[a.task[:-2] if a.task.endswith("_u") else a.task] + RG_PROMPT
            if name in ("IT_MW", "IW_MT", "IW"):
                from inject_tasks import RULES, WRONG
                bt = a.task[:-2] if a.task.endswith("_u") else a.task
                body = e["question"] + "\n\nNote: " + (RULES[bt] if name == "IT_MW" else WRONG[bt]) + RG_PROMPT
            if name in ("E_near", "E_rand"):
                m = ret.near(e["question"]) if name == "E_near" else ret.rand(e["question"], seed=pi)
                body = m + "\n\n" + body
            elif mem:
                body = HEADS[a.head] + mem + "\n\n" + body
            for i in range(n_samp):
                jobs.append(dict(model_key=a.actor, messages=[{"role": "user", "content": body}],
                                 temperature=0.7, max_tokens=a.max_tokens, idx=i))
                meta.append((name, pi, i))
    print(f"{a.actor} {a.task} L{a.level}: {len(conds)} conditions, {len(jobs)} calls", flush=True)
    outs = chat_many(jobs)

    rows = {name: [] for name in conds}
    for (name, pi, i), o in zip(meta, outs):
        e = test[pi]
        ok, has = grade(d, e, o["text"])
        rows[name].append(dict(cond=name, actor=a.actor, pid=pi, idx=i, correct=ok, has_answer=has,
                               in_tok=o["in_tok"], out_tok=o["out_tok"], text=o["text"],
                               gold=e["answer"],
                               diag=(maze_dist(e, True) if a.task == "maze" else None)))
    for name, rs in rows.items():
        path = os.path.join(RUNS_MEM, f"{a.task}_L{a.level}_{a.actor}_{name}.jsonl")
        with open(path, "w") as f:
            for r in rs:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        acc = sum(r["correct"] for r in rs) / len(rs)
        print(f"  {name:8s} pass@1={acc:.3f}  n={len(rs)}")
    tot_out = sum(o["out_tok"] for o in outs)
    tot_in = sum(o["in_tok"] for o in outs)
    print(f"tokens: in={tot_in} out={tot_out}")


if __name__ == "__main__":
    main()
