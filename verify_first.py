"""Replay of archived Countdown answers under a verify-first policy (Section 5, Appendix M): keep the unaided answer if it uses no @,
respects the number-use rule and reaches the target under ordinary arithmetic; otherwise use the answer given with the note.
The check needs neither the definition of @ nor the note. One archived response per item and condition (the first).
Writes verify_first.md."""
import json
from collections import Counter
from fractions import Fraction

import paper_data as pd
from inject_tasks import eval_expr


def load(task, actor, cond):
    p = pd.path(task, actor, cond)
    if not p: return None
    out = {}
    for l in open(p):
        r = json.loads(l); out.setdefault(r["pid"], r)
    return out


def checkable(e, r):
    x = pd._ans(r["text"])
    if x is None or "@" in str(x): return False
    try:
        v, used = eval_expr(str(x)); have = Counter(e["metadata"]["numbers"])
        return v == Fraction(e["answer"]) and all(used[k] <= have[k] for k in used)
    except Exception: return False


def main():
    md = ["# Verify-first policy replayed on archived Countdown answers", "",
          "| item set | configuration | note | n | unaided | with note | verify-first |", "|---|---|---|---|---|---|---|"]
    for task, name in (("countdown_at_u", "control"), ("countdown_at", "rule-required")):
        items = pd._inject(task)
        for c in pd.CONFIGS:
            alone = load(task, c[4], "M0")
            if not alone: continue
            for cond, note in (("K_wrong", "wrong"), ("K_oracle", "correct")):
                noted = load(task, c[4], cond)
                if not noted: continue
                ks = sorted(set(alone) & set(noted))
                pick = {k: alone[k] if checkable(items[k], alone[k]) else noted[k] for k in ks}
                n = [sum(bool(d[k]["correct"]) for k in ks) for d in (alone, noted, pick)]
                md.append(f"| {name} | {pd.label(c)} | {note} | {len(ks)} | {n[0]} | {n[1]} | {n[2]} |")
    open("verify_first.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    main()
