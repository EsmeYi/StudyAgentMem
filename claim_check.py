"""Check each movement claim of Gemini 3.1 Pro's induced Maze playbook against the feedback it saw while writing it
(Section 5): on the 40 training mazes (seed 4002), how often does each rule reproduce the correct distance?
Writes claim_check.md."""
import sys
from collections import deque

from inject_tasks import make_inject, _parse_maze


def dist(grid, wall, s, g, wrap, diag):
    H, W = len(grid), len(grid[0])
    moves = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
    d = {s: 0}; q = deque([s])
    while q:
        r, c = q.popleft()
        if (r, c) == g: return d[(r, c)]
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < H and 0 <= nc < W):
                if not wrap: continue
                nr, nc = nr % H, nc % W
            if grid[nr][nc] == wall or (nr, nc) in d: continue
            d[(nr, nc)] = d[(r, c)] + 1; q.append((nr, nc))
    return None


RULES = [("wrapping only (correct rule)", True, False),
         ("wrapping and diagonals (Pro's playbook)", True, True),
         ("diagonals without wrapping (wrong note)", False, True)]


def main():
    _, train = make_inject("maze_torus", 2, 40, seed=4002)   # the training mazes used in build_induced.py
    counts = {name: 0 for name, _, _ in RULES}
    for e in train:
        grid, wall, s, g = _parse_maze(e["question"]); gold = int(e["answer"])
        for name, wrap, diag in RULES:
            counts[name] += dist(grid, wall, s, g, wrap, diag) == gold
    md = ["# Claims of the induced Maze playbook checked against training feedback", "",
          f"Training mazes reproduced by each rule (of {len(train)}):", ""]
    md += [f"- {name}: {n}/{len(train)}" for name, n in counts.items()]
    open("claim_check.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
