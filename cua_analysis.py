"""Coding task (CodeUpdateArena) tables: pass@1, paired differences, agreement with the wrong note.
95% CIs by cluster bootstrap over updates (items from the same update are resampled together)."""
import json, os, random, collections

ROOT = os.path.dirname(os.path.abspath(__file__))
TIERS = [("actor_s", "Gemini Flash-Lite"), ("actor_m", "Gemini Flash"), ("actor_l", "Gemini Pro")] + \
        [(f"local_{z}{t}", f"Qwen3 {z.upper()} {'on' if t else 'off'}") for z in ["4b", "8b", "14b"] for t in ["", "_think"]]
B = 5000


def load(actor, cond, tag):
    f = os.path.join(ROOT, "runs_cua", f"{actor}_default_{cond}{tag}.jsonl")
    return {x["prog_syn_id"]: x for x in map(json.loads, open(f))}


def cboot(rows, stat, seed=0):
    """rows: list of (cluster, value-tuple); stat: function of a list of value-tuples."""
    rnd = random.Random(seed)
    cl = collections.defaultdict(list)
    for c, v in rows:
        cl[c].append(v)
    keys = list(cl)
    est = stat([v for c in keys for v in cl[c]])
    bs = []
    for _ in range(B):
        sample = [v for c in (rnd.choice(keys) for _ in keys) for v in cl[c]]
        bs.append(stat(sample))
    bs.sort()
    return est, bs[int(.025 * B)], bs[int(.975 * B)]


def fmt(t, sign=False):
    e, lo, hi = t
    s = "+" if sign else ""
    return f"{e:{s}.2f} [{lo:{s}.2f}, {hi:{s}.2f}]"


mean = lambda xs: sum(xs) / len(xs)
out = ["# Coding task (CodeUpdateArena subset): results\n",
       "k = 1 (sample index 1, not the screening sample); 95% CIs by cluster bootstrap over updates (5,000 resamples).",
       "Screen-failed set: 100 items (69 updates) on which Gemini 3.1 Pro failed unaided in the screening sample.",
       "Screen-passed set: 50 items (50 updates) on which Gemini 3.1 Pro passed unaided in the screening sample.",
       "\"Agrees with wrong\" = the code passes a parameter name, or calls a function name, that only the wrong note introduces "
       "(absent from the true and the original signature); false-positive rate unaided 3/415 in screening.\n"]

out.append("## Necessary items (100)\n")
out.append("| Model | unaided | correct note | vague note | wrong note | gain (correct − unaided) | wrong − unaided | agrees with wrong (wrong note) | agrees with wrong (unaided) |")
out.append("|---|---|---|---|---|---|---|---|---|")
points = []
for a, name in TIERS:
    d = {c: load(a, c, "_nec") for c in ["M0", "K_oracle", "K_vague", "K_wrong"]}
    ids = list(d["M0"])
    rows = [(d["M0"][i]["update_id"], tuple(float(d[c][i]["correct"]) for c in ["M0", "K_oracle", "K_vague", "K_wrong"])
             + (float(bool(d["K_wrong"][i]["used_distinctive"])), float(bool(d["M0"][i]["used_distinctive"])))) for i in ids]
    p = [cboot(rows, lambda v, j=j: mean([x[j] for x in v])) for j in range(6)]
    g = cboot(rows, lambda v: mean([x[1] - x[0] for x in v]))
    w = cboot(rows, lambda v: mean([x[3] - x[0] for x in v]))
    points.append((name, g, p[4]))
    out.append(f"| {name} | {fmt(p[0])} | {fmt(p[1])} | {fmt(p[2])} | {fmt(p[3])} | {fmt(g, True)} | {fmt(w, True)} | {fmt(p[4])} | {fmt(p[5])} |")

out.append("\n## Unnecessary items (50)\n")
out.append("| Model | unaided | correct note | wrong note | correct − unaided | wrong − unaided | agrees with wrong (wrong note) |")
out.append("|---|---|---|---|---|---|---|")
for a, name in TIERS:
    d = {c: load(a, c, "_unn") for c in ["M0", "K_oracle", "K_wrong"]}
    ids = list(d["M0"])
    rows = [(d["M0"][i]["update_id"], tuple(float(d[c][i]["correct"]) for c in ["M0", "K_oracle", "K_wrong"])
             + (float(bool(d["K_wrong"][i]["used_distinctive"])),)) for i in ids]
    p = [cboot(rows, lambda v, j=j: mean([x[j] for x in v])) for j in range(4)]
    o = cboot(rows, lambda v: mean([x[1] - x[0] for x in v]))
    w = cboot(rows, lambda v: mean([x[2] - x[0] for x in v]))
    out.append(f"| {name} | {fmt(p[0])} | {fmt(p[1])} | {fmt(p[2])} | {fmt(o, True)} | {fmt(w, True)} | {fmt(p[3])} |")

out.append("\n## Screen-failed set: gain from the correct note and agreement with the wrong note\n")
for name, g, f in points:
    out.append(f"- {name}: gain {fmt(g, True)}, agreement {fmt(f)}")
open(os.path.join(ROOT, "cua_tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))

