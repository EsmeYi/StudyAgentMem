"""Induced notes for the hidden-rule tasks: the author model attempts training puzzles, is shown the correct answer (feedback),
distils one lesson per puzzle and merges them into a playbook; keywords flag whether the playbook contains the hidden rule.
Writes mem/playbooks/<task>_L<level>_<author>_induced.json"""
import argparse
import json
import os
import re

from config import MEM
from inject_tasks import make_inject
from llm import chat_many
from rg_tasks import RG_PROMPT, extract_answer

DESC = {"maze_torus": "maze navigation puzzles (find the minimal number of steps from a start cell to a goal cell on a character grid)",
        "countdown_at": "countdown puzzles (build an arithmetic expression from given numbers that equals a target)"}
DISTILL = ("You attempted a puzzle of this type: {desc}. Your answer was {verdict}. The correct answer is {gold}. "
           "Compare your attempt with the correct answer and work out what you misunderstood about how this "
           "puzzle works. Write ONE short, reusable insight (2-3 sentences) that would help someone solve OTHER "
           "instances. Do not mention specific coordinates, numbers or the answer of this instance. "
           "Output only the insight.\n\nPuzzle:\n{problem}\n\nYour attempt:\n{solution}")
CONSOLIDATE = ("Below are insights collected from past attempts at {desc}. Consolidate them into a playbook of AT MOST "
               "8 bullet points (at most 250 words in total) for a future solver. Merge duplicates and keep the "
               "points that are best supported. Keep each bullet concrete and actionable. Output only the bullet "
               "list.\n\nInsights:\n{insights}")

RULE_RE = {"maze_torus": re.compile(r"wrap|torus|toroid|opposite (edge|side)|other side|off the (left|right|top|bottom)|loop(s|ing)? around|cyclic", re.I),
           "countdown_at": re.compile(r"@\s*(is|=|means|operator).{0,60}(\*|multipl|product|minus|subtract)|a\s*@\s*b\s*=\s*a\s*\*\s*b\s*-\s*a|multipl\w+ .{0,40}subtract\w+ .{0,20}(left|first)", re.I | re.S)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--author", default="actor_s")
    ap.add_argument("--task", required=True, choices=list(DESC))
    ap.add_argument("--n-train", type=int, default=40)
    a = ap.parse_args()
    d, train = make_inject(a.task, 2, a.n_train, seed=4002)
    _, test = make_inject(a.task, 2, 100, seed=3002)
    assert not ({e["question"] for e in train} & {e["question"] for e in test}), "training and test items overlap"
    sols = chat_many([dict(model_key=a.author, temperature=0.7, max_tokens=8192, idx=0,
                           messages=[{"role": "user", "content": e["question"] + RG_PROMPT}]) for e in train])
    ok = [d.score_answer(extract_answer(s["text"]) or "", e) == 1.0 for e, s in zip(train, sols)]
    print(f"{a.task} {a.author}: solved {sum(ok)}/{len(train)} (gold shown to distiller)")
    jobs = []
    for e, s, o in zip(train, sols, ok):
        jobs.append(dict(model_key=a.author, temperature=0.2, max_tokens=400, idx=0, messages=[{"role": "user", "content": DISTILL.format(
            desc=DESC[a.task], verdict="correct" if o else "incorrect", gold=e["answer"],
            problem=e["question"][:3000], solution=s["text"][-5000:])}]))
    ins = chat_many(jobs)
    lines = [f"- {o['text'].strip()}" for o in ins]
    pb = chat_many([dict(model_key=a.author, temperature=0.2, max_tokens=700, idx=0, messages=[{"role": "user", "content": CONSOLIDATE.format(
        desc=DESC[a.task], insights="\n".join(lines))}])])[0]["text"].strip()
    hit_ins = sum(bool(RULE_RE[a.task].search(l)) for l in lines)
    hit_pb = bool(RULE_RE[a.task].search(pb))
    path = os.path.join(MEM, "playbooks", f"{a.task}_L2_{a.author}_induced.json")
    json.dump(dict(task=a.task, author=a.author, n_train=len(train), n_success=sum(ok), insights=lines, playbook=pb,
                   rule_in_insights=hit_ins, rule_in_playbook=hit_pb), open(path, "w"), ensure_ascii=False, indent=1)
    print(f"rule keyword in {hit_ins}/{len(lines)} insights; in playbook: {hit_pb}\n{'-'*60}\n{pb}")


if __name__ == "__main__":
    main()
