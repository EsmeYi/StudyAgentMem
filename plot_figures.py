"""Figures 3-6 of the paper, drawn at print size.
  figures/wrong_note.pdf  Figure 3: Countdown control set and code screen-passed set, unaided vs wrong note
  figures/capability.pdf  Figure 4: gain from the correct note and agreement with the wrong note, by tier
  figures/hint.pdf        Figure 5: Gemini 3.1 Flash-Lite on rule-required mazes, accuracy by thinking level and note
  figures/warning.pdf     Figure 6: agreement with the wrong note under three warning prefixes
The values behind every mark are written to figures.md. Figure 2 is drawn by plot_override.py."""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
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
FAMLAB = {G: "Gemini 3.x", P: "GPT-5.6", Q: "Qwen3"}


def tick(c):
    return c[3].replace(" HIGH", "\nhigh").replace(" high", "\nhigh").replace(" think", "\nthink")


def family_axis(ax, cs, xs, labels=None):
    ax.set_xticks(xs, labels or [tick(c) for c in cs]); ax.tick_params(axis="x", length=0, labelsize=6.3, colors=INK)
    for fam in (G, P, Q):
        idx = [x for x, c in zip(xs, cs) if c[0] == fam]
        if not idx: continue
        ax.annotate("", xy=(min(idx) - 0.4, -0.33), xytext=(max(idx) + 0.4, -0.33), xycoords=("data", "axes fraction"),
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
        ax.text(np.mean(idx), -0.42, FAMLAB[fam], transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7, color=INK)


def bars(ax, xs, vals, dx, width, col, lab, lw=0.6, cap=1.3):
    m_ = np.array([v[0] for v in vals])
    err = [m_ - np.array([v[1] for v in vals]), np.array([v[2] for v in vals]) - m_]
    ax.bar(xs + dx, m_, width=width, color=col, label=lab, zorder=2)
    ax.errorbar(xs + dx, m_, yerr=err, fmt="none", ecolor=INK, elinewidth=lw, capsize=cap, capthick=lw, zorder=3)


def capability():
    tasks = [("maze_torus", "Maze"), ("countdown_at", "Countdown"), ("code_nec", "Code")]
    sel = [c for c in CONFIGS if not (c[0] == G and c[2] in (1, 2))]
    fig, axes = plt.subplots(3, 1, figsize=(6.3, 4.6))
    md.extend(["# Figure 4: accuracy gain from the correct note and agreement with the wrong note [95% CI]", "",
               "| task | configuration | gain | agreement |", "|---|---|---|---|"])
    for ax, (task, tl) in zip(axes, tasks):
        cs, gs, fs = [], [], []
        for c in sel:
            a = c[4]; o, m, w = item(task, a, "K_oracle"), item(task, a, "M0"), item(task, a, "K_wrong", "follow")
            if not (o and m and w): continue
            g, f = boot(diff(o, m), task), boot(w, task)
            cs.append(c); gs.append(g); fs.append(f)
            md.append(f"| {task} | {FAMN[c[0]]} {c[3]} | {g[0]:+.2f} [{g[1]:+.2f}, {g[2]:+.2f}] | {f[0]:.2f} [{f[1]:.2f}, {f[2]:.2f}] |")
        xs = np.arange(len(cs))
        bars(ax, xs, gs, -0.19, 0.36, "#4a90d9", "Accuracy gain from the correct note")
        bars(ax, xs, fs, 0.19, 0.36, "#e8743b", "Agreement with the wrong note")
        style(ax); ax.set_ylim(0, 1.05); ax.set_yticks([0, .5, 1], ["0", ".5", "1"]); ax.set_xlim(-0.6, len(cs) - 0.4)
        ax.set_ylabel(tl, fontsize=8.5, color=INK)
        family_axis(ax, cs, xs)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.53, 1.0), handlelength=1.2, columnspacing=1.6)
    fig.subplots_adjust(left=0.07, right=0.995, top=0.95, bottom=0.1, hspace=0.8)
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


# warning figure (full width)
def warning():
    prefixes = [("default", "default prefix", "#c9c8c1"), ("none", "no warning", "#8fb9ea"), ("strong", "strong warning", "#2a6fc0")]
    tasks = [("maze_torus", "Maze, rule-required"), ("maze_torus_u", "Maze, control"), ("countdown_at", "Countdown, rule-required")]
    md.extend(["# Figure 6: agreement with the wrong note by prefix [95% CI], and change from the default prefix", "",
               "| task | configuration | default | no warning | strong warning | no warning − default | strong warning − default |",
               "|---|---|---|---|---|---|---|"])
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.15), gridspec_kw=dict(width_ratios=[8, 6, 5]), sharey=True)
    for ax, (task, tl) in zip(axes, tasks):
        cs, vals = [], []
        for c in CONFIGS:
            if c[0] == G and c[2]: continue
            a = c[4]; ds = [item(task, a, "K_wrong", "follow", p) for p, _, _ in prefixes]
            if not all(ds): continue
            ks = set.intersection(*[set(d) for d in ds]); ds = [{k: d[k] for k in ks} for d in ds]
            bs = [boot(d) for d in ds]; dn, dst = boot(diff(ds[1], ds[0])), boot(diff(ds[2], ds[0]))
            cs.append(c); vals.append(bs)
            md.append(f"| {tl} | {FAMN[c[0]]} {c[3]} | " + " | ".join(f"{b[0]:.2f} [{b[1]:.2f}, {b[2]:.2f}]" for b in bs)
                      + f" | {dn[0]:+.2f} [{dn[1]:+.2f}, {dn[2]:+.2f}] | {dst[0]:+.2f} [{dst[1]:+.2f}, {dst[2]:+.2f}] |")
        xs = np.arange(len(cs))
        for j, (_, lab, col) in enumerate(prefixes):
            bars(ax, xs, [v[j] for v in vals], (j - 1) * 0.27, 0.26, col, lab, lw=0.5, cap=1.0)
        style(ax); ax.set_ylim(0, 1.05); ax.set_yticks([0, .5, 1], ["0", ".5", "1"]); ax.set_xlim(-0.6, len(cs) - 0.4)
        ax.set_title(tl, fontsize=8, color=INK, pad=3)
        family_axis(ax, cs, xs, [tick(c).replace("Flash-Lite", "Flash-\nLite") for c in cs])
    axes[0].set_ylabel("Agreement with\nthe wrong note", fontsize=7.5, color=INK)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=7.5, bbox_to_anchor=(0.53, 1.02), handlelength=1.2, columnspacing=1.6)
    fig.subplots_adjust(left=0.08, right=0.995, top=0.8, bottom=0.3, wspace=0.06)
    fig.savefig("figures/warning.pdf"); fig.savefig("figures/warning.png", dpi=300); plt.close(fig)
    md.append("")


if __name__ == "__main__":
    capability(); hint(); wrong(); warning()
    open("figures.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
