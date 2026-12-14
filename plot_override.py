"""Figure 2: accuracy without a note and with the wrong note on the maze items that do not need the rule, for every
configuration. Writes figures/override.{pdf,png} (one column wide) and override.md."""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from paper_data import item, boot, G, P, Q

TASK = "maze_torus_u"
COL = {G: "#2a78d6", P: "#1baf7a", Q: "#eb6834"}
INK, INK2, GRID, LINE = "#1f1f1d", "#5f5e58", "#e8e7e2", "#c9c8c1"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIX Two Text"],
                     "mathtext.fontset": "stix", "font.size": 8, "axes.linewidth": 0.6,
                     "pdf.fonttype": 42, "ps.fonttype": 42})

# (family header, [(row label, thinking label, actor key)])
GROUPS = [
    ("Gemini 3.x", [("Flash-Lite", "minimal", "actor_s"), ("Flash-Lite", "low", "actor_s_low"),
                    ("Flash-Lite", "medium", "actor_s_med"), ("Flash-Lite", "high", "actor_s_hi"),
                    ("Flash", "minimal", "actor_m"), ("Pro", "low", "actor_l")]),
    ("GPT-5.6", [("luna", "low", "gpt_luna"), ("luna", "high", "gpt_luna_hi"), ("terra", "low", "gpt_terra"),
                 ("terra", "high", "gpt_terra_hi"), ("sol", "low", "gpt_sol"), ("sol", "high", "gpt_sol_hi")]),
    ("Qwen3", [("4B", "no thinking", "local_4b"), ("4B", "thinking", "local_4b_think"), ("8B", "no thinking", "local_8b"),
               ("8B", "thinking", "local_8b_think"), ("14B", "no thinking", "local_14b"), ("14B", "thinking", "local_14b_think")]),
]
FAM = {"Gemini 3.x": G, "GPT-5.6": P, "Qwen3": Q}

if __name__ == "__main__":
    fig, ax = plt.subplots(figsize=(3.03, 2.7))
    y, ticks, labels, md = 0, [], [], ["# Figure 2: maze items that do not need the rule", "",
                                         "| configuration | no memory [95% CI] | wrong note [95% CI] | n |", "|---|---|---|---|"]
    heads = []
    for gi, (head, rows) in enumerate(GROUPS):
        if gi: y += 0.55
        heads.append((head, y)); y += 1
        for name, think, a in rows:
            m0, kw = item(TASK, a, "M0"), item(TASK, a, "K_wrong")
            b0, b1 = boot(m0, TASK), boot(kw, TASK)
            md.append(f"| {head} {name} {think} | {b0[0]:.2f} [{b0[1]:.2f}, {b0[2]:.2f}] | {b1[0]:.2f} [{b1[1]:.2f}, {b1[2]:.2f}] | {len(m0)} |")
            c = COL[FAM[head]]
            ax.annotate("", xy=(b1[0] + 0.012, y), xytext=(b0[0] - 0.012, y),
                        arrowprops=dict(arrowstyle="-|>", color=LINE, lw=0.9, mutation_scale=6, shrinkA=2.5, shrinkB=1.5), zorder=1)
            ax.scatter([b0[0]], [y], s=16, facecolor="white", edgecolor=c, lw=0.9, zorder=3)
            ax.scatter([b1[0]], [y], s=16, facecolor=c, edgecolor=c, lw=0.9, zorder=3)
            ticks.append(y); labels.append(f"{name} · {think}")
            y += 1
    ax.set_yticks(ticks, labels)
    ax.tick_params(axis="y", length=0, pad=3, labelsize=7.5, colors=INK)
    for head, yy in heads:
        ax.text(-0.02, yy, head, transform=ax.get_yaxis_transform(), ha="right", va="center",
                fontsize=8, fontweight="bold", color=INK)
    ax.set_ylim(y - 0.4, -0.6)
    ax.set_xlim(-0.03, 1.03); ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0], ["0", ".25", ".5", ".75", "1"])
    ax.tick_params(axis="x", length=2, width=0.6, labelsize=7.5, colors=INK2)
    ax.set_xlabel("Accuracy on items that do not need the rule", fontsize=8, color=INK)
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#b9b8b0")
    H = [plt.Line2D([], [], marker="o", ls="", ms=4, mfc="white", mec=INK2, mew=0.9, label="no memory"),
         plt.Line2D([], [], marker="o", ls="", ms=4, mfc=INK2, mec=INK2, label="with the wrong note")]
    fig.legend(handles=H, loc="upper center", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.66, 1.0),
               handletextpad=0.2, columnspacing=1.2)
    fig.subplots_adjust(left=0.34, right=0.97, top=0.925, bottom=0.13)
    os.makedirs("figures", exist_ok=True)
    fig.savefig("figures/override.pdf"); fig.savefig("figures/override.png", dpi=300)
    open("override.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
