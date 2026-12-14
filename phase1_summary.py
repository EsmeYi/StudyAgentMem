"""Preliminary study, summary of all cells (no API calls).
Per cell: M0 pass rate (M0b = samples 3-5 as baseline), paired difference of each condition, permutation p, Holm p, MDE,
equivalence (TOST: 90% CI within ±0.10) and no-answer rate. Writes phase1_summary.md."""
import math
import os

import analyze_mem
from analyze_mem import CONDS, per_item
from power_analysis import holm, perm_p, sd

ROOT = os.path.dirname(os.path.abspath(__file__))
MARGIN = 0.10


CELLS = []
for a, lab in [("actor_s", "Gemini 3.1-flash-lite")]:
    CELLS += [(lab, "runs_mem_power", "maze", 2, a), (lab, "runs_mem_crypt", "cryptarithm", 2, a),
              (lab, "runs_mem_cd", "countdown", 2, a)]
CELLS += [("Gemini 3.5-flash", "runs_mem_wrap", "maze", 2, "actor_m"),
          ("Gemini 3.5-flash", "runs_mem_crypt16", "cryptarithm", 2, "actor_m"),
          ("Gemini 3.5-flash", "runs_mem_wrap", "countdown", 2, "actor_m"),
          ("Gemini 3.1-pro", "runs_mem_strong", "maze", 3, "actor_l"),
          ("Gemini 3.1-pro", "runs_mem_strong", "cryptarithm", 3, "actor_l"),
          ("Gemini 3.1-pro", "runs_mem_wrap", "countdown", 3, "actor_l")]
for sz in ["1p7b", "4b", "8b", "14b"]:
    for think in ["", "_think"]:
        CELLS.append((f"Qwen3-{sz.replace('p', '.').upper()} {'think' if think else 'no-think'}",
                      "runs_mem_local_rescored", "maze", 2, f"local_{sz}{think}"))
        CELLS.append((f"Qwen3-{sz.replace('p', '.').upper()} {'think' if think else 'no-think'}",
                      "runs_mem_local", "countdown", 2, f"local_{sz}{think}"))


def noans(rows):
    return sum(1 for r in rows if not r.get("has_answer", True)) / len(rows)


def analyse(lab, d, task, level, actor):
    path = os.path.join(ROOT, d)
    analyze_mem.RUNS_MEM = path
    data = analyze_mem.load(task, level, actor)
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
        s = sd(df)
        se = s / math.sqrt(n)
        m = sum(df) / n
        tmp.append(dict(c=c, d=m, se=se, p=perm_p(df), na=noans(data[c]),
                        eq=(m - 1.645 * se > -MARGIN and m + 1.645 * se < MARGIN)))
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
    lines = ["| Model | Task | M0 (no-ans) | Condition: Δ vs M0 (Holm p; EQ = equivalent within ±0.10; * = Holm p<0.05) |", "|---|---|---|---|"]
    for r in res:
        cs = []
        for t in r["rows"]:
            tag = "*" if t["holm"] < 0.05 else ("EQ" if t["eq"] else "")
            cs.append(f"{t['c']} {t['d']:+.3f}{tag} (p={t['holm']:.2f}, na={t['na']:.2f})")
        lines.append(f"| {r['lab']} | {r['task']} L{r['level']} | {r['m0']:.3f} ({r['na0']:.2f}) | " + "; ".join(cs) + " |")
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(ROOT, "phase1_summary.md"), "w").write(txt + "\n")


if __name__ == "__main__":
    main()
