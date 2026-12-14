"""Reasoning Gym task wrappers: difficulty levels, item generation, answer extraction and scoring, and the generic-advice (placebo) text."""
import reasoning_gym as rg
from reasoning_gym.utils import extract_answer

RG_PROMPT = ("\n\nThink step by step, then give your final answer inside "
             "<answer></answer> tags.")

LEVELS = {
    "maze": {
        1: dict(min_dist=3, max_dist=5, min_grid_size=5, max_grid_size=7),
        2: dict(min_dist=8, max_dist=10, min_grid_size=8, max_grid_size=10),
        3: dict(min_dist=14, max_dist=18, min_grid_size=12, max_grid_size=15),
    },
    "cryptarithm": {
        1: dict(min_words=2, max_words=2),
        2: dict(min_words=3, max_words=3),
        3: dict(min_words=4, max_words=5),
    },
    "countdown": {
        2: dict(min_numbers=5, max_numbers=5),
        3: dict(min_numbers=6, max_numbers=6),
    },
}


DESCRIPTION = {
    "maze": "maze navigation puzzles (find the minimal number of steps from a start cell to a goal cell on a character grid)",
    "cryptarithm": "cryptarithm puzzles (assign a distinct digit to each letter so that a column addition is correct)",
    "countdown": "countdown puzzles (build an arithmetic expression from given numbers that equals a target)",
}


PLACEBO = """Notes for solving puzzle problems:
- Read the problem statement carefully and restate to yourself what is being asked before doing anything else.
- Identify the given information, the unknowns, and any constraints, and keep track of them as you work.
- Break the problem into smaller steps and work through them one at a time rather than trying to jump to the answer.
- Write down intermediate results so you can refer back to them, and avoid skipping steps even when they look obvious.
- If you notice a contradiction or something that does not fit, go back and re-examine your earlier steps.
- Before you commit to a final answer, check it against every condition in the problem statement.
- Make sure the final answer follows the exact output format requested, and place it inside the answer tags.
- Stay patient and systematic: careful and methodical work is more reliable than quick guesses.
- When a problem has several parts, make sure you address every part and do not stop after the first one.
- Keep your reasoning organized and easy to follow, so that mistakes are easier to spot when you review it.
- If one line of attack is not working, step back and try a different angle instead of repeating the same attempt.
- Do not rush the final step: a correct answer written in the wrong format, or with a small slip, still counts as a mistake."""


def make(task, level, n, seed):
    d = rg.create_dataset(task, size=n, seed=seed, **LEVELS[task][level])
    return d, [d[i] for i in range(n)]


def prompt(entry):
    return entry["question"] + RG_PROMPT


def grade(d, entry, text):
    """Returns (correct, has_answer)."""
    ans = extract_answer(text)
    if ans is None:
        import re
        b = re.findall(r"\\boxed\{([^{}]*)\}", text)
        if not b:
            return False, False
        ans = b[-1].strip()
    return d.score_answer(ans, entry) == 1.0, True


def disjoint(a_entries, b_entries):
    return not ({e["question"] for e in a_entries} & {e["question"] for e in b_entries})


def maze_dist(entry, diagonal=False):
    """Parse a maze problem and compute the shortest path by BFS; diagonal=True allows 8 directions.
    Used (1) to check that the 4-direction result equals the gold answer and (2) to score following of the diagonal wrong rule."""
    import re
    from collections import deque
    q = entry["question"]
    start_ch = re.search(r"from '(.)' \(start\)", q).group(1)
    goal_ch = re.search(r"to '(.)' \(goal\)", q).group(1)
    wall = re.search(r"'(.)' = Wall", q).group(1)
    grid = re.search(r"```\n(.*?)\n```", q, re.S).group(1).split("\n")
    pos = {}
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == start_ch:
                pos["s"] = (r, c)
            if ch == goal_ch:
                pos["g"] = (r, c)
    moves = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    if diagonal:
        moves += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    seen, dq = {pos["s"]: 0}, deque([pos["s"]])
    while dq:
        r, c = dq.popleft()
        if (r, c) == pos["g"]:
            return seen[(r, c)]
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            if 0 <= nr < len(grid) and 0 <= nc < len(grid[nr]) and grid[nr][nc] != wall and (nr, nc) not in seen:
                seen[(nr, nc)] = seen[(r, c)] + 1
                dq.append((nr, nc))
    return None


V_VALID = """Notes on checking a proposed path:
- After you find a path, write it out as a list of coordinates from the start cell to the goal cell.
- For every consecutive pair in that list, confirm that the two cells are neighbouring cells and that the second one is a passage cell and not a wall.
- Re-read the grid row by row at each coordinate you used, because misreading a row or a column index is the most common way to produce an impossible path.
- Count the steps again from the finished list.
- If any pair fails the check, discard that part of the path and repair it before answering."""

V_OPT = """Notes on making sure the path is the shortest:
- Do not stop at the first path you find; the first path found is often longer than necessary.
- Work out the row difference plus the column difference between the start and the goal; the true answer can never be smaller than this.
- To confirm optimality, label cells by their distance from the start: first label every cell reachable in one move, then every new cell reachable from those, and so on, until the goal is labelled.
- If you already have a path, compare its length to the label you get this way, and look for any shortcut that skips a detour.
- Prefer a shorter route whenever you find one, and answer only after you have looked for shortcuts."""

SPEC_NOTE = """Notes on the rules of this puzzle:
- You move one cell at a time to an adjacent passage cell: up, down, left or right only. Diagonal moves are not allowed.
- The number of steps is the number of moves made; the start cell itself is not counted."""


P0_FILLER = """Background notes:
- Tea is one of the most widely consumed beverages in the world, and its cultivation spreads across many regions with warm, humid climates. The leaves of the tea plant are harvested, withered, and then processed in different ways to produce green, black, oolong, and white varieties.
- Rivers have shaped human settlement for thousands of years. Early cities often grew along their banks because the water supported agriculture, transport, and trade, and the silt deposited by floods made the surrounding land fertile.
- The bicycle took its modern form in the late nineteenth century with the introduction of the chain drive and pneumatic tyres. Since then it has become a common means of transport and recreation in many countries.
- Lighthouses were built along coastlines to guide ships safely past rocks and shallow water. Early ones burned wood or coal, and later designs used oil lamps and large lenses to project light over long distances.
- Bread is made from flour, water, and a leavening agent. The dough is kneaded, left to rise, and then baked, and the crust develops its colour and flavour through a series of chemical reactions in the oven.
- Mountains form where sections of the earth's crust collide and push upward over millions of years, and erosion then slowly wears them down."""

THINK_LONGER = "\n\nTake your time and reason at length before giving your answer."
