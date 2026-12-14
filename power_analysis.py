"""Preliminary study: power and multiple-comparison summary from existing outputs (no API calls).
For each (run dir, task, level, actor):
  - paired difference of each condition against M0b (per item): Δ, permutation p, Holm-adjusted p;
  - minimum detectable difference (MDE, 80% power, two-sided α=0.05) = 2.8 × SE;
  - items needed for an equivalence test (TOST, α=0.05, 80% power) to show |effect| < 0.05.
Each item has k=3 samples, so per-item pass rates carry sampling noise; item counts are extrapolated from the current per-item variance."""
import math
import os
import random

from analyze_mem import CONDS, per_item

ROOT = os.path.dirname(os.path.abspath(__file__))
RUNS = {
    "weak": os.path.join(ROOT, "runs_mem_power"),
    "strong": os.path.join(ROOT, "runs_mem_strong"),
}
Z_A, Z_B2, Z_B = 1.645, 1.282, 0.84
MARGIN = 0.05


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


def sd(xs):
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def one(tag, runs_dir, task, level, actor):
    os.environ["RUNS_DIR"] = runs_dir
    import analyze_mem
    analyze_mem.RUNS_MEM = runs_dir
    data = analyze_mem.load(task, level, actor)
    if "M0" not in data:
        return
    m0b = per_item(data["M0"], {3, 4, 5})
    items = sorted(m0b)
    n = len(items)
    rows = []
    for c in CONDS:
        if c == "M0" or c not in data:
            continue
        pi = per_item(data[c], {0, 1, 2})
        if len(pi) != n:
            continue
        d = [pi[p] - m0b[p] for p in items]
        s = sd(d)
        se = s / math.sqrt(n)
        rows.append(dict(c=c, d=sum(d) / n, sd=s, se=se, p=perm_p(d), mde=2.8 * se,
                         n_eq=math.ceil(((Z_A + Z_B2) * s / MARGIN) ** 2),
                         n_det10=math.ceil(((1.96 + Z_B) * s / 0.10) ** 2)))
    adj = holm([r["p"] for r in rows])
    print(f"\n===== {tag} | {task} L{level} | {actor} | n={n} items (3 samples each) =====")
    print(f"{'cond':8s} {'Δ':>7s} {'sd/item':>8s} {'SE':>6s} {'p(perm)':>8s} {'p(Holm)':>8s} {'MDE':>6s} {'n for TOST ±.05':>16s} {'n to detect .10':>16s}")
    for r, a in zip(rows, adj):
        print(f"{r['c']:8s} {r['d']:+7.3f} {r['sd']:8.3f} {r['se']:6.3f} {r['p']:8.3f} {a:8.3f} {r['mde']:6.3f} {r['n_eq']:16d} {r['n_det10']:16d}")


def main():
    one("weak actor", RUNS["weak"], "maze", 2, "actor_s")
    one("strong actor", RUNS["strong"], "maze", 3, "actor_l")
    one("strong actor", RUNS["strong"], "cryptarithm", 3, "actor_l")


if __name__ == "__main__":
    main()
