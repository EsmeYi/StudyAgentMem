"""Correlation, across model configurations, between the gain from the correct note and the share of answers that
follow the wrong note (Section 3.2). Pearson r with a 95% CI from 2,000 joint resamples of items; Spearman rho.
Writes correlations.md."""
import numpy as np
from paper_data import CONFIGS, item, boot, diff

rng = np.random.default_rng(0)
TASKS = ["maze_torus", "countdown_at", "code_nec"]


def points(task):
    pts = []
    for c in CONFIGS:
        a = c[4]
        g = diff(item(task, a, "K_oracle"), item(task, a, "M0"))
        f = item(task, a, "K_wrong", "follow")
        if g and f: pts.append(dict(cfg=c, g=g, f=f))
    return pts


def joint_r(pts, sub=None, nb=2000):
    sub = range(len(pts)) if sub is None else sub
    pts = [pts[i] for i in sub]
    xs = np.array([np.mean(list(p["g"].values())) for p in pts]); ys = np.array([np.mean(list(p["f"].values())) for p in pts])
    r = np.corrcoef(xs, ys)[0, 1]
    rk = lambda v: np.argsort(np.argsort(v))
    rho = np.corrcoef(rk(xs), rk(ys))[0, 1]
    allk = sorted(set().union(*[set(p["g"]) | set(p["f"]) for p in pts]))
    gk = [(np.array(list(p["g"].keys())), np.array(list(p["g"].values()))) for p in pts]
    fk = [(np.array(list(p["f"].keys())), np.array(list(p["f"].values()))) for p in pts]
    pos = {k: i for i, k in enumerate(allk)}
    gi = [np.array([pos[k] for k in ks]) for ks, _ in gk]; fi = [np.array([pos[k] for k in ks]) for ks, _ in fk]
    rs = []
    for _ in range(nb):
        w = np.bincount(rng.integers(0, len(allk), len(allk)), minlength=len(allk))
        bx = [(v * w[i]).sum() / max(1, w[i].sum()) for (_, v), i in zip(gk, gi)]
        by = [(v * w[i]).sum() / max(1, w[i].sum()) for (_, v), i in zip(fk, fi)]
        rs.append(np.corrcoef(bx, by)[0, 1])
    lo, hi = np.nanpercentile(rs, [2.5, 97.5])
    return r, lo, hi, rho, xs, ys


if __name__ == "__main__":
    md = ["# Gain from the correct note and share following the wrong note, per configuration",
          "(95% CI: paired item bootstrap; code: cluster bootstrap over updates)", ""]
    rob = []
    for task in TASKS:
        pts = points(task)
        r, lo, hi, rho, xs, ys = joint_r(pts)
        md += [f"## {task}: {len(pts)} configurations; Pearson r = {r:.2f} [{lo:.2f}, {hi:.2f}], Spearman rho = {rho:.2f}", "",
               "| configuration | gain from correct note [95% CI] | follows wrong note [95% CI] | items (gain / follow) |", "|---|---|---|---|"]
        for p in pts:
            fam, tier, th, lab, a = p["cfg"]
            gx = boot(p["g"], task); fy = boot(p["f"], task)
            md.append(f"| {fam} {lab} | {gx[0]:+.2f} [{gx[1]:+.2f}, {gx[2]:+.2f}] | {fy[0]:.2f} [{fy[1]:.2f}, {fy[2]:.2f}] | {len(p['g'])} / {len(p['f'])} |")
        md.append("")
        for thr in (0.2, 0.4):
            sub = [i for i in range(len(pts)) if xs[i] > thr]
            if len(sub) >= 4:
                rr, bl, bh, rh, _, _ = joint_r(pts, sub)
                rob.append(f"- {task}, gain > {thr}: {len(sub)} configurations; Pearson r = {rr:.2f} [{bl:.2f}, {bh:.2f}], Spearman rho = {rh:.2f}")
    md += ["## Configurations with a substantial gain only", ""] + rob + [""]
    open("correlations.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
