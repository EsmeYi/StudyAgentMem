"""Figures 3-6 of the paper, drawn at print size.
  figures/wrong_note.pdf  Figure 3: Countdown control set and code screen-passed set, unaided vs wrong note
  figures/capability.pdf  Figure 4: gain from the correct note and agreement with the wrong note, by tier
  figures/hint.pdf        Figure 5: Gemini 3.1 Flash-Lite on rule-required mazes, accuracy by thinking level and note
  figures/warning.pdf     Figure 6: warning prefixes, change in agreement with the wrong note
The values behind every mark are written to figures.md. Figure 2 is drawn by plot_override.py."""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.transforms import blended_transform_factory
from paper_data import CONFIGS, item, boot, diff, G, P, Q

COL = {G: "#2a78d6", P: "#1baf7a", Q: "#eb6834"}
FAMN = {G: "Gemini 3.x", P: "GPT-5.6", Q: "Qwen3"}
INK, INK2, GRID, LINE, AX = "#1f1f1d", "#5f5e58", "#e8e7e2", "#c9c8c1", "#b9b8b0"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIX Two Text"],
                     "mathtext.fontset": "stix", "font.size": 8, "axes.linewidth": 0.6,
                     "pdf.fonttype": 42, "ps.fonttype": 42})
md = []


def mean(v): return float(np.mean(list(v.values())))


def style(ax, grid="y"):
    ax.grid(axis=grid, color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color(AX)
    ax.tick_params(colors=INK2, labelsize=7.5, width=0.6, length=2)


def cfg(fam, tier, step):
    for c in CONFIGS:
        if c[0] == fam and c[1] == tier and c[2] == step: return c
    return None


def highest(fam, tier):
    steps = [c for c in CONFIGS if c[0] == fam and c[1] == tier]
    c = max(steps, key=lambda c: c[2])
    return c if c[2] > 0 else None


# capability figure (full width)
def capability():
    tasks = [("maze_torus", "Maze"), ("countdown_at", "Countdown"), ("code_nec", "Code")]
    rows = [("gain", "Gain from the\ncorrect note"), ("follow", "Agreement with\nthe wrong note")]
    fig, axes = plt.subplots(2, 3, figsize=(6.3, 2.7), sharex=True)
    md.extend(["# Figure 4: mean over items", "", "| task | family | tier | reasoning setting | gain | agreement |", "|---|---|---|---|---|---|"])
    off = {G: -0.07, P: 0.0, Q: 0.07}
    for j, (task, tl) in enumerate(tasks):
        for fam in (G, P, Q):
            for which, ls, fc in (("low", "-", None), ("high", (0, (3, 2)), "white")):
                xs, gs, fs = [], [], []
                for tier in (0, 1, 2):
                    c = cfg(fam, tier, 0) if which == "low" else highest(fam, tier)
                    if c is None: continue
                    a = c[4]; o, m, w = item(task, a, "K_oracle"), item(task, a, "M0"), item(task, a, "K_wrong", "follow")
                    if not (o and m and w): continue
                    g = mean(diff(o, m)); f = mean(w)
                    xs.append(tier + off[fam]); gs.append(g); fs.append(f)
                    md.append(f"| {task} | {FAMN[fam]} | {tier} | {c[3]} | {g:+.2f} | {f:.2f} |")
                for i, ys in enumerate((gs, fs)):
                    ax = axes[i, j]
                    if len(xs) > 1: ax.plot(xs, ys, ls=ls, color=COL[fam], lw=1.2, zorder=2)
                    ax.scatter(xs, ys, s=18, facecolor=fc or COL[fam], edgecolor=COL[fam], lw=1.0, zorder=3)
        axes[0, j].set_title(tl, fontsize=8.5, color=INK, pad=4)
    for i, (_, rl) in enumerate(rows):
        for j in range(3):
            ax = axes[i, j]; style(ax)
            ax.set_ylim(-0.05, 1.05); ax.set_yticks([0, 0.5, 1], ["0", ".5", "1"] if j == 0 else ["", "", ""])
            ax.set_xlim(-0.3, 2.3); ax.set_xticks([0, 1, 2], ["lower tier", "middle tier", "upper tier"])
        axes[i, 0].set_ylabel(rl, fontsize=8, color=INK)
    H = [plt.Line2D([], [], color=COL[f], lw=1.2, marker="o", ms=4, label=FAMN[f]) for f in (G, P, Q)]
    H += [plt.Line2D([], [], color=INK2, lw=1.2, marker="o", ms=4, label="lowest reasoning setting"),
          plt.Line2D([], [], color=INK2, lw=1.2, ls=(0, (3, 2)), marker="o", ms=4, mfc="white", label="highest reasoning setting")]
    fig.legend(handles=H, loc="upper center", ncol=5, frameon=False, fontsize=7.5, bbox_to_anchor=(0.54, 1.0),
               handlelength=2.2, columnspacing=1.4)
    fig.subplots_adjust(left=0.1, right=0.99, top=0.85, bottom=0.09, hspace=0.2, wspace=0.08)
    fig.savefig("figures/capability.pdf"); fig.savefig("figures/capability.png", dpi=300); plt.close(fig)
    md.append("")


# thinking figure (one column)
def hint():
    cols = [("actor_s", "MINIMAL"), ("actor_s_low", "LOW"), ("actor_s_med", "MEDIUM"), ("actor_s_hi", "HIGH")]
    lines = [("K_oracle", "correct rule", INK, "-", 1.3, "o"),
             ("K_vague", "vague note (H1)", COL[G], "-", 1.8, "o"),
             ("K_h2", "H2", "#8fb9ea", "-", 1.0, "s"),
             ("K_h3", "H3", "#8fb9ea", "-", 1.0, "^"),
             ("M0", "unaided", "#9a998f", (0, (3, 2)), 1.0, "o")]
    fig, ax = plt.subplots(figsize=(3.03, 2.05))
    md.extend(["# Figure 5: Gemini 3.1 Flash-Lite, rule-required mazes, accuracy [95% CI]", "", "| note | " + " | ".join(c for _, c in cols) + " |", "|---" * 5 + "|"])
    for cond, lab, col, ls, lw, mk in lines:
        ys, cells = [], []
        for a, _ in cols:
            v = item("maze_torus", a, cond); b = boot(v); ys.append(b[0]); cells.append(f"{b[0]:.2f} [{b[1]:.2f}, {b[2]:.2f}]")
        md.append(f"| {lab} | " + " | ".join(cells) + " |")
        ax.plot(range(4), ys, ls=ls, color=col, lw=lw, marker=mk, ms=3.6, mfc=col if ls == "-" else "white", mec=col, label=lab,
                zorder=3 if cond == "K_vague" else 2)
    style(ax)
    ax.set_xticks(range(4), [c for _, c in cols]); ax.set_xlim(-0.2, 3.2)
    ax.set_ylim(-0.04, 1.04); ax.set_yticks([0, 0.25, 0.5, 0.75, 1], ["0", ".25", ".5", ".75", "1"])
    ax.set_xlabel("Thinking level (Gemini 3.1 Flash-Lite)", fontsize=8, color=INK)
    ax.set_ylabel("Accuracy, rule-required mazes", fontsize=8, color=INK)
    ax.legend(loc="upper left", frameon=False, fontsize=7, handlelength=2.0, borderaxespad=0.1, labelspacing=0.25)
    fig.subplots_adjust(left=0.15, right=0.98, top=0.97, bottom=0.19)
    fig.savefig("figures/hint.pdf"); fig.savefig("figures/hint.png", dpi=300); plt.close(fig)
    md.append("")


# wrong-note figure (full width)
ROWS15 = [(G, "Flash-Lite · minimal", "actor_s"), (G, "Flash · minimal", "actor_m"), (G, "Pro · low", "actor_l"),
          (P, "luna · low", "gpt_luna"), (P, "luna · high", "gpt_luna_hi"), (P, "terra · low", "gpt_terra"),
          (P, "terra · high", "gpt_terra_hi"), (P, "sol · low", "gpt_sol"), (P, "sol · high", "gpt_sol_hi"),
          (Q, "4B · thinking off", "local_4b"), (Q, "4B · thinking on", "local_4b_think"), (Q, "8B · thinking off", "local_8b"),
          (Q, "8B · thinking on", "local_8b_think"), (Q, "14B · thinking off", "local_14b"), (Q, "14B · thinking on", "local_14b_think")]


def wrong():
    fig = plt.figure(figsize=(6.3, 2.5))
    gs = GridSpec(1, 2, figure=fig, wspace=0.12)
    ypos, y, heads = {}, 0, []
    for fam in (G, P, Q):
        if y: y += 0.55
        heads.append((fam, y)); y += 1
        for f_, lab, a in ROWS15:
            if f_ == fam: ypos[a] = y; y += 1
    ymax = y
    md.extend(["# Figure 3: Countdown control set and code screen-passed set", "", "| task | configuration | unaided [95% CI] | wrong note [95% CI] | n |", "|---|---|---|---|---|"])
    for k, (task, tl) in enumerate([("countdown_at_u", "(a) Countdown control set"), ("code_unn", "(b) Code screen-passed set")]):
        ax = fig.add_subplot(gs[0, k])
        for fam, lab, a in ROWS15:
            m0, kw = item(task, a, "M0"), item(task, a, "K_wrong")
            yy = ypos[a]
            if not (m0 and kw): continue
            b0, b1 = boot(m0, task), boot(kw, task)
            md.append(f"| {task} | {FAMN[fam]} {lab} | {b0[0]:.2f} [{b0[1]:.2f}, {b0[2]:.2f}] | {b1[0]:.2f} [{b1[1]:.2f}, {b1[2]:.2f}] | {len(m0)} |")
            ax.annotate("", xy=(b1[0] + 0.012, yy), xytext=(b0[0] - 0.012, yy),
                        arrowprops=dict(arrowstyle="-|>", color=LINE, lw=0.9, mutation_scale=6, shrinkA=2.5, shrinkB=1.5), zorder=1)
            ax.scatter([b0[0]], [yy], s=16, facecolor="white", edgecolor=COL[fam], lw=0.9, zorder=3)
            ax.scatter([b1[0]], [yy], s=16, facecolor=COL[fam], edgecolor=COL[fam], lw=0.9, zorder=3)
        style(ax, "x"); ax.spines["left"].set_visible(False)
        ax.set_ylim(ymax - 0.4, -0.6); ax.set_xlim(-0.03, 1.03)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", ".25", ".5", ".75", "1"])
        ax.set_yticks([ypos[a] for _, _, a in ROWS15], [lab for _, lab, _ in ROWS15] if k == 0 else [""] * 15)
        ax.tick_params(axis="y", length=0, labelsize=7.2, colors=INK)
        ax.set_title(tl, fontsize=8, color=INK, loc="left")
        ax.set_xlabel("Accuracy", fontsize=8, color=INK)
        if k == 0:
            for fam, yy in heads:
                ax.text(-0.02, yy, FAMN[fam], transform=ax.get_yaxis_transform(), ha="right", va="center",
                        fontsize=8, fontweight="bold", color=INK)
    md.append("")
    H = [plt.Line2D([], [], marker="o", ls="", ms=4, mfc="white", mec=INK2, mew=0.9, label="unaided"),
         plt.Line2D([], [], marker="o", ls="", ms=4, mfc=INK2, mec=INK2, label="with the wrong note")]
    fig.legend(handles=H, loc="upper center", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.6, 1.0), columnspacing=1.4)
    fig.subplots_adjust(left=0.165, right=0.985, top=0.86, bottom=0.15)
    fig.savefig("figures/wrong_note.pdf"); fig.savefig("figures/wrong_note.png", dpi=300); plt.close(fig)
    md.append("")


# warning figure (column width)
WLAB = {"actor_s": "Flash-Lite", "actor_m": "Flash", "actor_l": "Pro", "gpt_luna": "luna", "gpt_terra": "terra", "gpt_sol": "sol",
        "local_4b": "Qwen3 4B", "local_8b": "Qwen3 8B", "local_14b": "Qwen3 14B",
        "local_4b_think": "Qwen3 4B think", "local_8b_think": "Qwen3 8B think", "local_14b_think": "Qwen3 14B think"}
FAMP = {G: "Gemini ", P: "GPT-5.6 ", Q: ""}


def warning():
    rows, heads, y = [], [], 0
    md.extend(["# Figure 6: agreement with the wrong note, warning prefix minus default prefix", "",
               "| task | configuration | prefix | difference [95% CI] |", "|---|---|---|---|"])
    for task, tl in (("maze_torus", "Maze, rule-required"), ("maze_torus_u", "Maze, control"), ("countdown_at", "Countdown, rule-required")):
        block = []
        for c in CONFIGS:
            if c[0] == G and c[2]: continue
            a = c[4]; d = item(task, a, "K_wrong", "follow")
            n_, s_ = item(task, a, "K_wrong", "follow", "none"), item(task, a, "K_wrong", "follow", "strong")
            if not (d and n_ and s_): continue
            ks = set(d) & set(n_) & set(s_); d = {k_: d[k_] for k_ in ks}
            bs = {}
            for nm, other in (("no warning", n_), ("strong warning", s_)):
                bs[nm] = boot(diff(other, d))
                md.append(f"| {tl} | {FAMN[c[0]]} {c[3]} | {nm} | {bs[nm][0]:+.2f} [{bs[nm][1]:+.2f}, {bs[nm][2]:+.2f}] |")
            block.append((c[0], FAMP[c[0]] + WLAB.get(a, a), bs))
        if not block: continue
        if y: y += 0.4
        heads.append((tl, y)); y += 1
        for fam, lab, bs in block:
            rows.append((y, fam, lab, bs)); y += 1
    fig, ax = plt.subplots(figsize=(3.03, 3.05))
    ax.axvspan(-0.10, 0.10, color="#f0efea", zorder=0); ax.axvline(0, color="#8a8a84", lw=0.6, zorder=1)
    for yy, fam, lab, bs in rows:
        for nm, dy, fc in (("no warning", -0.17, "white"), ("strong warning", 0.17, COL[fam])):
            b = bs[nm]
            ax.plot([b[1], b[2]], [yy + dy, yy + dy], color=COL[fam], lw=0.8, alpha=0.8, zorder=2)
            ax.scatter([b[0]], [yy + dy], s=11, marker="o" if nm == "no warning" else "s", facecolor=fc, edgecolor=COL[fam], lw=0.8, zorder=3)
    style(ax, "x"); ax.spines["left"].set_visible(False)
    ax.set_ylim(y - 0.4, -0.6); ax.set_xlim(-0.36, 0.36)
    ax.set_yticks([r[0] for r in rows], [r[2] for r in rows]); ax.tick_params(axis="y", length=0, labelsize=7, colors=INK)
    for tl, yy in heads:
        ax.text(0.01, yy, tl, transform=blended_transform_factory(fig.transFigure, ax.transData), ha="left", va="center",
                fontsize=7.5, fontweight="bold", color=INK)
    ax.set_xticks([-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3], ["−.3", "−.2", "−.1", "0", ".1", ".2", ".3"])
    ax.set_xlabel("Change in agreement with the wrong note", fontsize=8, color=INK)
    H = [plt.Line2D([], [], marker="o", ls="", ms=4, mfc="white", mec=INK2, mew=0.9, label="no warning"),
         plt.Line2D([], [], marker="s", ls="", ms=3.6, mfc=INK2, mec=INK2, label="strong warning")]
    fig.legend(handles=H, loc="upper center", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.66, 1.0), columnspacing=1.4)
    fig.subplots_adjust(left=0.33, right=0.98, top=0.93, bottom=0.11)
    fig.savefig("figures/warning.pdf"); fig.savefig("figures/warning.png", dpi=300); plt.close(fig)
    md.append("")


if __name__ == "__main__":
    capability(); hint(); wrong(); warning()
    open("figures.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
