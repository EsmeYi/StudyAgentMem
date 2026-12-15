"""Preliminary study: pool of worked examples and retrieval. Pool = solutions Gemini 3.1 Flash-Lite got right on training puzzles (seed 1000+level), with full reasoning.
E_near = the k most similar examples from the pool; E_rand = k random examples (controls for the presence of examples)."""
import json
import os
import random
import re

from config import MEM
from llm import chat_many
from retrieval import TfidfIndex
from rg_tasks import RG_PROMPT, disjoint, grade, make

HEAD_EX = ("Worked examples of similar puzzles, solved correctly earlier, follow. "
           "They may or may not be relevant; use your own judgment.\n\n")


def build_pool(task, level, actor, n_pool=120):
    path = os.path.join(MEM, "pools", f"{task}_L{level}_{actor}.json")
    if os.path.exists(path):
        return json.load(open(path))
    d, train = make(task, level, n_pool, seed=1000 + level)
    _, test = make(task, level, 200, seed=2000 + level)
    assert disjoint(train, test)
    sols = chat_many([dict(model_key=actor, messages=[{"role": "user", "content": e["question"] + RG_PROMPT}],
                           temperature=0.7, max_tokens=8192, idx=0) for e in train])
    pool = []
    for e, s in zip(train, sols):
        ok, has = grade(d, e, s["text"])
        if ok:
            pool.append(dict(question=e["question"], solution=s["text"]))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(pool, open(path, "w"), ensure_ascii=False)
    print(f"pool {task} L{level} {actor}: {len(pool)}/{len(train)} correct", flush=True)
    return pool


def _grid_size(q):
    m = re.search(r"```\n(.*?)\n```", q, re.S)
    if not m:
        return None
    rows = m.group(1).split("\n")
    return len(rows), len(rows[0])


class Retriever:
    def __init__(self, task, pool, k=3, max_sol=2500):
        self.task, self.pool, self.k, self.max_sol = task, pool, k, max_sol
        self.index = TfidfIndex([p["question"] for p in pool])

    def _fmt(self, items):
        parts = []
        for i, p in enumerate(items, 1):
            parts.append(f"Example {i}\nProblem:\n{p['question']}\n\nSolution:\n{p['solution'][:self.max_sol]}")
        return HEAD_EX + "\n\n---\n\n".join(parts)

    def near(self, question):
        order = self.index.top(question, len(self.pool))
        if self.task == "maze":
            g = _grid_size(question)
            rank = {i: r for r, i in enumerate(order)}
            def key(i):
                gi = _grid_size(self.pool[i]["question"])
                dist = abs(gi[0] - g[0]) + abs(gi[1] - g[1]) if g and gi else 99
                return (dist, rank[i])
            order = sorted(order, key=key)
        order = [i for i in order if self.pool[i]["question"] != question]
        return self._fmt([self.pool[i] for i in order[:self.k]])

    def rand(self, question, seed):
        rng = random.Random(seed)
        idx = rng.sample(range(len(self.pool)), min(self.k, len(self.pool)))
        return self._fmt([self.pool[i] for i in idx])
