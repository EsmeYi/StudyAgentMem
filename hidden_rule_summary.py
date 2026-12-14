"""Per-cell summary of the hidden-rule tasks (no API calls): pass@1 (mean over items), no-answer rate, and the
share of answers that follow the wrong rule.

Writes hidden_rule_gemini.md (Gemini, default prefix), hidden_rule_qwen.md (Qwen3) and hidden_rule_llama.md
(Llama 3.1 8B with repetition penalty 1.1, Appendix J)."""
import glob
import json
import os
import re
from collections import Counter, defaultdict
from fractions import Fraction

from reasoning_gym.utils import extract_answer

from inject_tasks import AT_WRONG, eval_expr, make_inject

TASKS = ["maze_torus", "countdown_at"]
GEMINI = [("actor_s", "Flash-Lite"), ("actor_m", "Flash"), ("actor_l", "Pro")]
GEMINI_CONDS = ["M0", "P", "K_oracle", "K_dilute", "K_vague", "K_wrong", "K_prompt", "K_induced", "K_induced_L"]
LOCAL_CONDS = ["M0", "K_oracle", "K_vague", "K_wrong", "K_induced", "K_induced_L"]
TESTS = {t: make_inject(t, 2, 100, 3002) for t in TASKS}


def read(path):
    return [json.loads(line) for line in open(path)]


def answer(text):
    x = extract_answer(text)
    if x is None:
        boxed = re.findall(r"\\boxed\{([^{}]*)\}", text)
        x = boxed[-1] if boxed else None
    return x


def follows_wrong(task, rows):
    """Share of samples whose answer is the one implied by the wrong rule."""
    _, items = TESTS[task]
    hit = 0
    for r in rows:
        e = items[r["pid"]]
        x = answer(r["text"])
        if x is None:
            continue
        try:
            if task == "maze_torus":
                diag = e["metadata"]["diag"]
                hit += diag is not None and diag != e["metadata"]["torus"] and int(str(x).strip()) == diag
            else:
                _, used = eval_expr(str(x))
                have = Counter(e["metadata"]["numbers"])
                hit += ("@" in str(x) and all(used[k] <= have[k] for k in used)
                        and eval_expr(str(x), AT_WRONG)[0] == Fraction(e["answer"]))
        except Exception:
            pass
    return hit / len(rows)


def cell(rows):
    by_item = defaultdict(list)
    for r in rows:
        by_item[r["pid"]].append(r["correct"])
    acc = sum(sum(v) / len(v) for v in by_item.values()) / len(by_item)
    no_answer = sum(1 for r in rows if not r["has_answer"]) / len(rows)
    return len(by_item), acc, no_answer


def gemini_table():
    lines = ["| task | model | condition | items | pass@1 | no answer | follows wrong rule |", "|---|---|---|---|---|---|---|"]
    for task in TASKS:
        for actor, label in GEMINI:
            for cond in GEMINI_CONDS:
                paths = [p for d in ("runs_mem_inject", "runs_mem_inject_ind")
                         for p in [f"{d}/{task}_L2_{actor}_{cond}.jsonl"] if os.path.exists(p)]
                if not paths:
                    continue
                rows = read(paths[0])
                if not rows:
                    continue
                n, acc, na = cell(rows)
                fw = f"{follows_wrong(task, rows):.2f}" if cond == "K_wrong" else ""
                lines.append(f"| {task} | {label} | {cond} | {n} | {acc:.3f} | {na:.2f} | {fw} |")
    return lines


def local_table(run_dir):
    pattern = re.compile(r"(maze_torus|countdown_at)_L2_(local_[a-z0-9]+?)(_think)?_(" + "|".join(LOCAL_CONDS) + r")$")
    out = []
    for path in sorted(glob.glob(f"{run_dir}/*_L2_local_*.jsonl")):
        m = pattern.match(os.path.basename(path)[:-6])
        if not m:
            continue
        task, model, think, cond = m.group(1), m.group(2), bool(m.group(3)), m.group(4)
        rows = read(path)
        if not rows:
            continue
        n, acc, na = cell(rows)
        fw = follows_wrong(task, rows) if cond == "K_wrong" else None
        out.append((task, model.replace("local_", ""), "on" if think else "off", cond, n, acc, na, fw))
    out.sort(key=lambda r: (r[0], r[1], r[2], LOCAL_CONDS.index(r[3])))
    lines = ["| task | model | thinking | condition | items | pass@1 | no answer | follows wrong rule |", "|---|---|---|---|---|---|---|---|"]
    for task, model, think, cond, n, acc, na, fw in out:
        lines.append(f"| {task} | {model} | {think} | {cond} | {n} | {acc:.3f} | {na:.2f} | {'' if fw is None else f'{fw:.2f}'} |")
    return lines


if __name__ == "__main__":
    for name, lines in (("hidden_rule_gemini.md", gemini_table()),
                        ("hidden_rule_qwen.md", local_table("runs_mem_inject_qwen")),
                        ("hidden_rule_llama.md", local_table("runs_mem_inject_llama_rp"))):
        open(name, "w").write("\n".join(lines) + "\n")
        print(f"wrote {name}")
