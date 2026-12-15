"""Item-level comparisons quoted in Section 3 and the strong-warning versus no-warning table (Appendix K).

Usage: python item_comparisons.py .
"""

import argparse
import sys
from pathlib import Path
from statistics import mean

from scipy.stats import binomtest


def paired_values(data, task, actor, first, second):
    a = data.item(task, actor, first)
    b = data.item(task, actor, second)
    common = sorted(a.keys() & b.keys())
    return {k: a[k] for k in common}, {k: b[k] for k in common}


def binary_changes(first, second):
    if first.keys() != second.keys() or not (set(first.values()) | set(second.values())) <= {0, 1}:
        raise ValueError("Binary paired outcomes required")
    gains = sum(second[k] > first[k] for k in first)
    losses = sum(second[k] < first[k] for k in first)
    return gains, losses


def item_comparisons(data):
    for task, actor, first, second in (
        ("countdown_at_u", "gpt_sol", "M0", "K_oracle"),
        ("countdown_at_u", "gpt_sol", "M0", "K_wrong"),
        ("code_unn", "actor_l", "M0", "K_wrong"),
        ("maze_torus", "gpt_sol", "K_prompt", "IT_MW"),
        ("countdown_at", "gpt_sol", "K_prompt", "IT_MW"),
        ("maze_torus", "actor_l", "K_induced_L", "K_oracle"),
    ):
        a, b = paired_values(data, task, actor, first, second)
        delta, lo, hi = data.boot(data.diff(b, a), task)
        print(f"{task} {actor} {first} -> {second}, n={len(a)}: "
              f"{mean(a.values()):.3f} -> {mean(b.values()):.3f}, "
              f"delta={delta:.3f} [{lo:.3f}, {hi:.3f}]")
        if first == "M0":
            gains, losses = binary_changes(a, b)
            print(f"  failures to successes={gains}, successes to failures={losses}")


def warning_comparisons(data):
    direct = []
    default_intervals = []
    for task in ("maze_torus", "maze_torus_u", "countdown_at"):
        for family, _, step, _, actor in data.CONFIGS:
            if family == data.G and step:
                continue
            conditions = [data.item(task, actor, "K_wrong", "follow", head)
                          for head in ("default", "none", "strong")]
            if not all(conditions):
                continue
            default, none, strong = conditions
            common = sorted(default.keys() & none.keys() & strong.keys())
            default, none, strong = [{k: values[k] for k in common} for values in conditions]
            for other in (none, strong):
                default_intervals.append(data.boot(data.diff(other, default))[1:])
            increases, decreases = binary_changes(none, strong)
            discordant = increases + decreases
            p = binomtest(increases, discordant, 0.5).pvalue if discordant else 1.0
            estimate, lo, hi = data.boot(data.diff(strong, none))
            direct.append((p, task, actor, len(common), sum(none.values()),
                           sum(strong.values()), increases, decreases, estimate, lo, hi))

    print("Default-referenced intervals containing zero:",
          sum(lo <= 0 <= hi for lo, hi in default_intervals), "/", len(default_intervals))
    print("Default-referenced intervals within +/-0.10:",
          sum(lo >= -0.10 - 1e-12 and hi <= 0.10 + 1e-12 for lo, hi in default_intervals))
    adjusted = 0.0
    for rank, (p, task, actor, n, before, after, up, down, delta, lo, hi) in enumerate(sorted(direct)):
        adjusted = max(adjusted, min(1.0, p * (len(direct) - rank)))
        print(f"{task} {actor}, n={n}: no warning={before:.0f}, strong warning={after:.0f}, "
              f"new matches={up}, lost matches={down}, delta={delta:.4f} [{lo:.4f}, {hi:.4f}], "
              f"exact p={p:.5f}, Holm p={adjusted:.5f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replication_package", type=Path)
    package = parser.parse_args().replication_package.resolve()
    if not (package / "paper_data.py").is_file():
        parser.error("Pass the replication_package directory containing paper_data.py")
    sys.path.insert(0, str(package))
    import paper_data

    item_comparisons(paper_data)
    warning_comparisons(paper_data)
