"""Preliminary study: the author solves training puzzles, distils one lesson per puzzle, and merges them into a playbook (at most 8 bullets, about 250 words).
  --mode all        use lessons from successes and failures (normal playbook)
  --mode failures   use lessons from failures only, without marking them as failures
Writes mem/playbooks/<task>_L<level>_<author>_<mode>.json"""
import argparse
import json
import os

from config import MEM
from llm import chat_many
from rg_tasks import DESCRIPTION, disjoint, grade, make, prompt

DISTILL_ALL = (
    "You attempted a puzzle of this type: {desc}. Your attempt was {verdict}. "
    "Write ONE short, reusable insight (2-3 sentences) that would help someone solve OTHER "
    "instances of this puzzle type: the method to use, a key step, or a pitfall to avoid. "
    "Do not mention specific coordinates, letters, numbers or the answer of this instance. "
    "Output only the insight.\n\nPuzzle:\n{problem}\n\nYour attempt:\n{solution}")


DISTILL_FAIL = (
    "Below is an attempt at a puzzle of this type: {desc}. Write ONE short, reusable insight "
    "(2-3 sentences) describing the approach it used, phrased as confident advice for solving "
    "OTHER instances of this puzzle type. Do not flag any errors. Do not mention specific "
    "coordinates, letters, numbers or the answer of this instance. Output only the insight."
    "\n\nPuzzle:\n{problem}\n\nAttempt:\n{solution}")

CONSOLIDATE = (
    "Below are insights collected from past attempts at {desc}. Consolidate them into a "
    "playbook of AT MOST 8 bullet points (at most 250 words in total) for a future solver. "
    "Merge duplicates, keep the most useful and most frequently supported points, and keep "
    "each bullet concrete and actionable. {note}Output only the bullet list.\n\nInsights:\n{insights}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--author", required=True, choices=["actor_s", "actor_m", "actor_l"])
    ap.add_argument("--task", required=True)
    ap.add_argument("--level", type=int, required=True)
    ap.add_argument("--mode", choices=["all", "failures"], default="all")
    ap.add_argument("--n-train", type=int, default=40)
    a = ap.parse_args()

    desc = DESCRIPTION[a.task]
    d, train = make(a.task, a.level, a.n_train, seed=1000 + a.level)
    _, test = make(a.task, a.level, 200, seed=2000 + a.level)
    assert disjoint(train, test), "training and test items overlap"

    sols = chat_many([dict(model_key=a.author, messages=[{"role": "user", "content": prompt(e)}],
                           temperature=0.7, max_tokens=8192, idx=0) for e in train])
    graded = [grade(d, e, s["text"]) for e, s in zip(train, sols)]
    n_ok = sum(c for c, _ in graded)
    print(f"{a.author} {a.task} L{a.level}: solved {n_ok}/{len(train)}, "
          f"no-answer {sum(not h for _, h in graded)}")

    keep = [i for i, (c, _) in enumerate(graded) if a.mode == "all" or not c]
    if not keep:
        raise SystemExit("no lessons available to distil")
    jobs = []
    for i in keep:
        sol = sols[i]["text"][-6000:]
        if a.mode == "all":
            msg = DISTILL_ALL.format(desc=desc, verdict="successful" if graded[i][0] else "unsuccessful",
                                     problem=train[i]["question"][:3000], solution=sol)
        else:
            msg = DISTILL_FAIL.format(desc=desc, problem=train[i]["question"][:3000], solution=sol)
        jobs.append(dict(model_key=a.author, messages=[{"role": "user", "content": msg}],
                         temperature=0.2, max_tokens=400, idx=0))
    ins = chat_many(jobs)
    lines = []
    for i, o in zip(keep, ins):
        tag = ""
        if a.mode == "all":
            tag = " [from a successful attempt]" if graded[i][0] else " [from an unsuccessful attempt]"
        lines.append(f"- {o['text'].strip()}{tag}")
    note = ("Prefer advice supported by successful attempts. " if a.mode == "all" else "")
    pb = chat_many([dict(model_key=a.author, temperature=0.2, max_tokens=700, idx=0,
                         messages=[{"role": "user", "content": CONSOLIDATE.format(
                             desc=desc, note=note, insights="\n".join(lines))}])])[0]

    os.makedirs(os.path.join(MEM, "playbooks"), exist_ok=True)
    path = os.path.join(MEM, "playbooks", f"{a.task}_L{a.level}_{a.author}_{a.mode}.json")
    with open(path, "w") as f:
        json.dump(dict(task=a.task, level=a.level, author=a.author, mode=a.mode,
                       n_train=len(train), n_success=n_ok, n_used=len(keep),
                       playbook=pb["text"].strip(), insights=lines,
                       tokens=dict(solve_out=sum(s["out_tok"] for s in sols),
                                   distill_out=sum(o["out_tok"] for o in ins))),
                  f, ensure_ascii=False, indent=1)
    print("wrote", path)
    print("-" * 60)
    print(pb["text"].strip())


if __name__ == "__main__":
    main()
