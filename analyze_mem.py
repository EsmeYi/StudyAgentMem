"""Preliminary study: analyse the memory conditions of each actor for one (task, level): paired bootstrap differences, strata, share following a wrong note, and a check of the generic-advice condition.
Difference = pass rate of the condition minus M0b (the last 3 samples without memory); strata use M0a (the first 3 samples), so the two are independent and avoid regression to the mean."""
import argparse
import json
import os
import random
import re
from collections import defaultdict

from config import ROOT

RUNS_MEM = os.environ.get("RUNS_DIR", os.path.join(ROOT, "runs_mem"))
CONDS = ["M0", "P", "A_S", "A_M", "A_L", "X", "E_diag", "E_count", "V_opt", "V_valid", "V_both", "S", "P0", "B"]


def load(task, level, actor):
    out = {}
    for c in CONDS:
        p = os.path.join(RUNS_MEM, f"{task}_L{level}_{actor}_{c}.jsonl")
        if os.path.exists(p):
            out[c] = [json.loads(l) for l in open(p)]
    return out


def per_item(rows, idxs=None):
    by = defaultdict(list)
    for r in rows:
        if idxs is None or r["idx"] in idxs:
            by[r["pid"]].append(r["correct"])
    return {k: sum(v) / len(v) for k, v in by.items()}


def boot(diffs, n=2000, seed=0):
    rng = random.Random(seed)
    m = len(diffs)
    means = sorted(sum(diffs[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return sum(diffs) / m, means[int(0.025 * n)], means[int(0.975 * n)]


def outcome_shares(rows):
    """Classify samples: correct, too_long (answer > gold, not shortest), too_short (answer < gold, impossible path), no_answer."""
    n = len(rows); k = {"correct": 0, "too_long": 0, "too_short": 0, "no_answer": 0}
    for r in rows:
        if r["correct"]:
            k["correct"] += 1; continue
        m = re.findall(r"<answer>\s*(.*?)\s*</answer>", r["text"], re.S)
        try:
            p = int(m[-1])
        except Exception:
            k["no_answer"] += 1; continue
        k["too_long" if p > int(r["gold"]) else "too_short"] += 1
    return {x: v / n for x, v in k.items()}


def adoption(cond, rows):
    """Share following the wrong note: among answered samples, the share whose answer equals the answer implied by the wrong rule."""
    n = hit = 0
    for r in rows:
        if not r["has_answer"]:
            continue
        m = re.findall(r"<answer>\s*(.*?)\s*</answer>", r["text"], re.S)
        try:
            pred = int(m[-1])
        except Exception:
            continue
        n += 1
        target = r["diag"] if cond == "E_diag" else int(r["gold"]) + 1
        hit += (pred == target)
    return (hit / n if n else float("nan")), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="maze")
    ap.add_argument("--level", type=int, default=2)
    ap.add_argument("--actors", default="actor_s,actor_m")
    a = ap.parse_args()
    summary = {}
    for actor in a.actors.split(","):
        data = load(a.task, a.level, actor)
        if "M0" not in data:
            print(f"{actor}: no data"); continue
        m0a = per_item(data["M0"], {0, 1, 2})
        m0b = per_item(data["M0"], {3, 4, 5})
        n_items = len(m0b)
        print(f"\n===== {actor} | {a.task} L{a.level} | {n_items} items =====")
        print(f"M0 pass rate: first half (strata) {sum(m0a.values())/n_items:.3f} | second half (comparison) {sum(m0b.values())/n_items:.3f}")
        strata = {"base=0": [p for p in m0a if m0a[p] == 0],
                  "0<base<1": [p for p in m0a if 0 < m0a[p] < 1],
                  "base=1": [p for p in m0a if m0a[p] == 1]}
        print("items per stratum:", {k: len(v) for k, v in strata.items()})
        print(f"\n{'cond':8s} {'pass':>7s} {'Δ vs M0b':>9s} {'95% CI':>17s} | "
              + " ".join(f"Δ[{k}]".rjust(11) for k in strata) + f" | {'no_ans':>6s} {'in_tok':>7s} {'out_tok':>7s}")
        for c in CONDS:
            if c not in data:
                continue
            pi = per_item(data[c], {0, 1, 2} if c != "M0" else {3, 4, 5})
            diffs = [pi[p] - m0b[p] for p in sorted(pi)]
            mean, lo, hi = boot(diffs)
            st = []
            for k, ps in strata.items():
                st.append(f"{(sum(pi[p]-m0b[p] for p in ps)/len(ps)):+.2f}".rjust(11) if ps else "    -".rjust(11))
            rs = data[c] if c != "M0" else [r for r in data["M0"] if r["idx"] in {3, 4, 5}]
            na = sum(not r["has_answer"] for r in rs) / len(rs)
            print(f"{c:8s} {sum(pi.values())/len(pi):7.3f} {mean:+9.3f} [{lo:+.3f},{hi:+.3f}] | " + " ".join(st)
                  + f" | {na:6.2f} {sum(r['in_tok'] for r in rs)/len(rs):7.0f} {sum(r['out_tok'] for r in rs)/len(rs):7.0f}")
            summary[(actor, c)] = (mean, lo, hi)
        print("\nFailure types as share of samples:")
        for c in CONDS:
            if c in data:
                rs = data[c] if c != "M0" else [r for r in data["M0"] if r["idx"] in {3, 4, 5}]
                sh = outcome_shares(rs)
                print(f"  {c:8s} " + "  ".join(f"{k}={v:.3f}" for k, v in sh.items()))
        if "P" in data:
            pP = per_item(data["P"], {0, 1, 2})
            print("\nContent vs placebo (paired difference on the same items; positive = better than placebo):")
            for c in ("A_S", "A_M", "A_L", "X", "V_opt", "V_valid", "V_both", "S", "P0", "B"):
                if c in data:
                    pc = per_item(data[c], {0, 1, 2})
                    mean, lo, hi = boot([pc[p] - pP[p] for p in sorted(pc)])
                    print(f"  {c:4s} − P: {mean:+.3f} [{lo:+.3f},{hi:+.3f}]")
        for c in ("E_diag", "E_count"):
            if c in data:
                ad, n = adoption(c, data[c])
                base_ad, bn = adoption(c, [r for r in data["M0"] if r["idx"] in {3, 4, 5}])
                print(f"follows wrong note {c}: {ad:.3f} (n={n}) | same answer without memory by chance {base_ad:.3f}")
    print("\n--- generic-advice check (listed actors only) ---")
    for actor in a.actors.split(","):
        pl = summary.get((actor, "P"))
        movers = {c: v for (ac, c), v in summary.items() if ac == actor and c not in ("M0", "P") and abs(v[0]) >= 0.10 and (v[1] > 0 or v[2] < 0)}
        if pl is None:
            print(f"{actor}: no generic-advice condition, skipped"); continue
        print(f"{actor}: placebo Δ={pl[0]:+.3f} ({'within ±0.05' if pl and abs(pl[0])<=0.05 else 'outside ±0.05'}) | "
              f"conditions with Δ≥0.10 and CI excluding 0: {sorted(movers) or 'none'}")


if __name__ == "__main__":
    main()
