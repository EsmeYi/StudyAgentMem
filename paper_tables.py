"""Appendix tables (per-configuration results, Tables 5-10; ALFWorld, Table 11) and numbers quoted in the text.
Writes paper/gen/tab_perconfig.tex, paper/gen/tab_alf.tex and paper_tables.md."""
import os
import numpy as np
from paper_data import CONFIGS, item, boot, diff, G, P, Q

os.makedirs("paper/gen", exist_ok=True)
FAMN = {G: "Gemini", P: "GPT-5.6", Q: "Qwen3"}


def label(c):
    """Row label as in the paper, e.g. Gemini Flash-Lite low, GPT-5.6 luna high, Qwen3 4B think."""
    if c[0] == G:
        tier, *think = c[3].split()
        return " ".join(["Gemini", tier] + [t.lower() for t in think])
    return f"{FAMN[c[0]]} {c[3]}"


def f2(x): return f"{x:.2f}"


def sd(x):   # short signed: +.46 / $-$.71
    s = f"{abs(x):.2f}".lstrip("0") if abs(x) < 1 else f"{abs(x):.2f}"
    if s.startswith("."): pass
    return ("$-$" if x < -0.005 else "+") + s if abs(x) >= 0.005 else "\\phantom{+}.00"


def ss(x):   # unsigned, for CI bounds
    s = f"{abs(x):.2f}"; s = s[1:] if s.startswith("0") else s
    return ("$-$" if x < -0.005 else "") + s


def mean(v): return float(np.mean(list(v.values())))


# per-configuration tables (appendix)
def ci(v, task):
    b = boot(v, task); return rf"{f2(b[0])}\,{{\tiny[{ss(b[1])},{ss(b[2])}]}}"

APP = [("maze_torus", "Maze, rule-required (100 items; agreement on the 80 items where the wrong rule changes the answer)",
        [("M0", "acc"), ("P", "acc"), ("K_oracle", "acc"), ("K_vague", "acc"), ("K_wrong", "acc"), ("K_prompt", "acc"), ("K_dilute", "acc"), ("K_wrong", "follow")]),
       ("countdown_at", "Countdown, rule-required (100 items; Gemini Pro 50)",
        [("M0", "acc"), ("P", "acc"), ("K_oracle", "acc"), ("K_vague", "acc"), ("K_wrong", "acc"), ("K_prompt", "acc"), ("K_dilute", "acc"), ("K_wrong", "follow")]),
       ("maze_torus_u", "Maze, control (100 items)", [("M0", "acc"), ("P", "acc"), ("K_oracle", "acc"), ("K_vague", "acc"), ("K_wrong", "acc"), ("L_oracle", "acc"), ("L_wrong", "acc")]),
       ("countdown_at_u", "Countdown, control (100 items; Gemini Flash and Pro 50)", [("M0", "acc"), ("P", "acc"), ("K_oracle", "acc"), ("K_vague", "acc"), ("K_wrong", "acc")]),
       ("code_nec", "Code, failed in the Gemini screening run (100 items, 69 updates)", [("M0", "acc"), ("P", "acc"), ("K_oracle", "acc"), ("K_vague", "acc"), ("K_wrong", "acc"), ("K_prompt", "acc"), ("K_wrong", "follow")]),
       ("code_unn", "Code, passed in the Gemini screening run (50 items)", [("M0", "acc"), ("K_oracle", "acc"), ("K_wrong", "acc"), ("K_wrong", "follow")])]
CH = {"M0": "none", "P": "generic", "K_oracle": "correct", "K_vague": "vague", "K_wrong": "wrong", "K_prompt": "in task", "K_dilute": "diluted",
      "L_oracle": "lesson, corr.", "L_wrong": "lesson, wrong"}
A = []
for task, title, cols in APP:
    rows = []
    for c in CONFIGS:
        cells = [item(task, c[4], cond, met) for cond, met in cols]
        if all(x is None for x in cells): continue
        rows.append(f"    {label(c)} & " + " & ".join("--" if x is None else ci(x, task) for x in cells) + r" \\")
    head = " & ".join(CH[cd] + (" (agree)" if met == "follow" else "") for cd, met in cols)
    A += [r"\begin{table*}[p]", r"  \centering\scriptsize", r"  \setlength{\tabcolsep}{3pt}", r"  \begin{tabular}{@{}l" + "c" * len(cols) + "@{}}",
          r"    \toprule", f"    Configuration & {head} \\\\", r"    \midrule"] + rows + \
         [r"    \bottomrule", r"  \end{tabular}", rf"  \caption{{{title}. Accuracy (pass@1) per condition with 95\% CI; ``agree'': share of answers that agree with the wrong note.}}",
          rf"  \label{{tab:pc-{task.replace('_', '-')}}}", r"\end{table*}", ""]
open("paper/gen/tab_perconfig.tex", "w").write("\n".join(A) + "\n")

# ALFWorld table (appendix)
ALFC = [("M0", "none"), ("P", "generic"), ("K_vague", "vague"), ("K_oracle", "playbook"), ("K_wrong_type", "wrong-type pb."), ("K_wrong", "wrong-syntax pb.")]
AL = [r"\begin{table*}[t]", r"  \centering\footnotesize", r"  \setlength{\tabcolsep}{3pt}", r"  \begin{tabular}{@{}ll" + "c" * len(ALFC) + "c@{}}", r"    \toprule",
      "    Instructions & Model & " + " & ".join(n for _, n in ALFC) + r" & wrong-syntax actions \\", r"    \midrule"]
for S in ("S0", "S1"):
    for a, lab in [("actor_s", "Gemini Flash-Lite"), ("actor_m", "Gemini Flash"), ("actor_l", "Gemini Pro"), ("gpt_luna", "GPT-5.6 luna"), ("gpt_terra", "GPT-5.6 terra"), ("gpt_sol", "GPT-5.6 sol")]:
        cells = []
        for cond, _ in ALFC:
            v = item(f"alf_{S}", a, cond)
            cells.append("--" if v is None else f"{f2(mean(v))} ({len(v)})")
        fw = item(f"alf_{S}", a, "K_wrong", "follow")
        AL.append(f"    {S} & {lab} & " + " & ".join(cells) + f" & {f2(mean(fw))} \\\\")
    if S == "S0": AL.append(r"    \midrule")
AL += [r"    \bottomrule", r"  \end{tabular}",
       r"  \caption{ALFWorld success rate per condition (number of games in parentheses). S0: no command formats in the instructions; S1: correct formats listed. "
       r"Wrong-type playbook: the playbook of another task type. Last column: mean within-game share of steps that use the wrong placement or pickup syntax under the wrong-syntax playbook.}",
       r"  \label{tab:alf}", r"\end{table*}"]
open("paper/gen/tab_alf.tex", "w").write("\n".join(AL) + "\n")

# numbers quoted in the text
md = ["# Numbers quoted in the text", ""]
# ALFWorld look-at games
md += ["## ALFWorld look_at_obj_in_light: none / playbook / wrong-syntax playbook (S0)", ""]
for a, lab in [("actor_s", "Gemini Flash-Lite"), ("actor_m", "Gemini Flash"), ("actor_l", "Gemini Pro"), ("gpt_luna", "GPT-5.6 luna"), ("gpt_terra", "GPT-5.6 terra"), ("gpt_sol", "GPT-5.6 sol")]:
    cells = []
    for cond in ("M0", "K_oracle", "K_wrong"):
        v = item("alf_S0", a, cond); ks = [k for k in v if "look_at_obj_in_light" in k]
        cells.append(f"{int(sum(v[k] for k in ks))}/{len(ks)}")
    md.append(f"- {lab}: " + " / ".join(cells))
# conflicts
md += ["", "## Conflicts (accuracy; IT_MW = correct rule in the task + wrong memory; IW_MT = wrong rule in the task + correct memory; IW = wrong rule in the task alone)", "",
       "| task | configuration | K_prompt | IT_MW | IW_MT | IW | K_wrong2 | n |", "|---|---|---|---|---|---|---|---|"]
for task in ("maze_torus", "maze_torus_u", "countdown_at"):
    for c in CONFIGS:
        vals = [item(task, c[4], cd) for cd in ("K_prompt", "IT_MW", "IW_MT", "IW", "K_wrong2")]
        if all(v is None for v in vals[1:]): continue
        ns = {len(v) for v in vals[1:] if v}
        md.append(f"| {task} | {label(c)} | " + " | ".join("--" if v is None else f2(mean(v)) for v in vals) + f" | {sorted(ns)} |")
# second wrong rules
md += ["", "## Second wrong rules on rule-required sets: agreement with the second wrong rule (Maze: two steps per wrap; Countdown: a@b = ab - b), K_wrong2 vs correct note", ""]
for task in ("maze_torus", "countdown_at"):
    for c in CONFIGS:
        w = item(task, c[4], "K_wrong2", "follow2")
        if not w: continue
        o = item(task, c[4], "K_oracle", "follow2")
        md.append(f"- {task}, {label(c)}: accuracy {int(round(sum(item(task, c[4], 'K_wrong2').values())))}/{len(w)}, agreement {int(round(sum(w.values())))}/{len(w)}; with the correct note {mean(o):.0%}")
# induced notes
md += ["", "## Induced notes (accuracy): K_induced (Flash-Lite author) / K_induced_L (Pro author)", ""]
for task in ("maze_torus", "countdown_at"):
    for c in CONFIGS:
        v1, v2 = item(task, c[4], "K_induced"), item(task, c[4], "K_induced_L")
        if v1 or v2: md.append(f"- {task}, {label(c)}: " + " / ".join("--" if v is None else f2(mean(v)) for v in (v1, v2)))
# lesson voice
md += ["", "## Lesson voice on the Maze control set (agreement with the wrong rule): lesson minus plain note, 95% CI", ""]
for c in CONFIGS:
    e, l = item("maze_torus_u", c[4], "K_wrong", "follow"), item("maze_torus_u", c[4], "L_wrong", "follow")
    lo, lc = item("maze_torus_u", c[4], "L_oracle"), item("maze_torus_u", c[4], "K_oracle")
    if e and l:
        b = boot(diff(l, e)); b2 = boot(diff(lo, lc))
        md.append(f"- {label(c)}: agreement with plain note {mean(e):.2f}, lesson minus plain {b[0]:+.2f} [{b[1]:+.2f}, {b[2]:+.2f}]; accuracy, correct rule as lesson minus plain {b2[0]:+.2f} [{b2[1]:+.2f}, {b2[2]:+.2f}]")
# generic advice
md += ["", "## Generic advice minus unaided (accuracy, 95% CI)", ""]
for task in ("maze_torus", "countdown_at", "maze_torus_u", "countdown_at_u", "code_nec", "alf_S0", "alf_S1"):
    for c in CONFIGS:
        p_, m0 = item(task, c[4], "P"), item(task, c[4], "M0")
        if p_ and m0:
            b = boot(diff(p_, m0), task); md.append(f"- {task}, {label(c)}: {b[0]:+.2f} [{b[1]:+.2f}, {b[2]:+.2f}]")
open("paper_tables.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
