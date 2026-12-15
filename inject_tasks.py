"""Hidden-rule task variants: the task text does not state the rule, and answers are computed by program under the rule.
  maze_torus  : the grid wraps around (left edge to right edge, top to bottom). Only items where the torus shortest path is shorter than the plain one are kept.
  countdown_at: the problem lists the operator @ without defining it (a@b = a*b - a). Only targets reachable with @ but not without it are kept.
Interface as in reasoning_gym datasets: make_inject(task, level, n, seed) -> (d, entries),
d.score_answer(answer, entry) -> 1.0/0.0; entry has question / answer / metadata."""
import ast
import random
import re
from collections import Counter, deque
from fractions import Fraction

import reasoning_gym as rg

from rg_tasks import LEVELS

AT_DEF = lambda a, b: a * b - a
AT_WRONG = lambda a, b: a * b + a
AT_WRONG2 = lambda a, b: a * b - b


# maze_torus
def _parse_maze(q):
    start_ch = re.search(r"from '(.)' \(start\)", q).group(1)
    goal_ch = re.search(r"to '(.)' \(goal\)", q).group(1)
    wall = re.search(r"'(.)' = Wall", q).group(1)
    grid = re.search(r"```\n(.*)\n```\nLegend", q, re.S).group(1).split("\n")
    s = g = None
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == start_ch:
                s = (r, c)
            if ch == goal_ch:
                g = (r, c)
    return grid, wall, s, g


def bfs(grid, wall, s, g, wrap=False, diag=False):
    H, W = len(grid), len(grid[0])
    moves = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
    seen, dq = {s: 0}, deque([s])
    while dq:
        r, c = dq.popleft()
        if (r, c) == g:
            return seen[(r, c)]
        for dr, dc in moves:
            nr, nc = r + dr, c + dc
            if wrap:
                nr, nc = nr % H, nc % W
            elif not (0 <= nr < H and 0 <= nc < W):
                continue
            if grid[nr][nc] != wall and (nr, nc) not in seen:
                seen[(nr, nc)] = seen[(r, c)] + 1
                dq.append((nr, nc))
    return None


def bfs_cost(grid, wall, s, g, wrap_cost=2):
    """Shortest path where a wrapping move costs wrap_cost (Dijkstra); used to score the second wrong rule."""
    import heapq
    H, W = len(grid), len(grid[0]); dist = {s: 0}; pq = [(0, s)]
    while pq:
        d, (r, c) = heapq.heappop(pq)
        if (r, c) == g: return d
        if d > dist.get((r, c), 1e9): continue
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nr, nc = r + dr, c + dc
            cost = 1
            if not (0 <= nr < H and 0 <= nc < W):
                nr, nc, cost = nr % H, nc % W, wrap_cost
            if grid[nr][nc] == wall: continue
            nd = d + cost
            if nd < dist.get((nr, nc), 1e9):
                dist[(nr, nc)] = nd; heapq.heappush(pq, (nd, (nr, nc)))
    return None


class _Scorer:
    def score_answer(self, answer, entry):
        try:
            return 1.0 if int(str(answer).strip()) == int(entry["answer"]) else 0.0
        except Exception:
            return 0.0


def make_maze_torus(level, n, seed):
    src = rg.create_dataset("maze", size=max(20 * n, 400), seed=seed, **LEVELS["maze"][level])
    out = []
    for i in range(len(src)):
        e = src[i]
        try:
            grid, wall, s, g = _parse_maze(e["question"])
        except Exception:
            continue
        if s is None or g is None:
            continue

        inner = [row[1:-1] for row in grid[1:-1]]
        q = e["question"].replace("\n".join(grid), "\n".join(inner))
        s, g = (s[0] - 1, s[1] - 1), (g[0] - 1, g[1] - 1)
        if min(s) < 0 or min(g) < 0:
            continue
        grid = inner
        e = dict(e, question=q)
        plain = bfs(grid, wall, s, g)
        torus = bfs(grid, wall, s, g, wrap=True)
        if plain is None or torus is None or torus >= plain:
            continue
        diag = bfs(grid, wall, s, g, diag=True)
        out.append(dict(question=e["question"], answer=str(torus),
                        metadata=dict(plain=plain, torus=torus, diag=diag, wrap2=bfs_cost(grid, wall, s, g, 2))))
        if len(out) == n:
            break
    return _Scorer(), out


# countdown_at
def reach(nums, with_at):
    """Subset DP: mask -> {value: expression string}. With with_at=False only + - * / are used."""
    k = len(nums)
    R = {}
    for i, x in enumerate(nums):
        R[1 << i] = {Fraction(x): str(x)}
    for mask in range(1, 1 << k):
        if mask in R:
            continue
        cur = {}
        sub = (mask - 1) & mask
        while sub:
            other = mask ^ sub
            if sub < other:
                for a, ea in R[sub].items():
                    for b, eb in R[other].items():
                        for v, ex in ((a + b, f"({ea}+{eb})"), (a - b, f"({ea}-{eb})"), (b - a, f"({eb}-{ea})"),
                                      (a * b, f"({ea}*{eb})")):
                            cur.setdefault(v, ex)
                        if b != 0:
                            cur.setdefault(a / b, f"({ea}/{eb})")
                        if a != 0:
                            cur.setdefault(b / a, f"({eb}/{ea})")
                        if with_at:
                            cur.setdefault(AT_DEF(a, b), f"({ea}@{eb})")
                            cur.setdefault(AT_DEF(b, a), f"({eb}@{ea})")
            sub = (sub - 1) & mask
        R[mask] = cur
    full = (1 << k) - 1
    allv = {}
    for mask in range(1, full + 1):
        for v, ex in R[mask].items():
            allv.setdefault(v, ex)
    return allv


def eval_expr(expr, at=AT_DEF):
    """Safe evaluation of + - * / @ and parentheses; returns (Fraction, multiset of numbers used)."""
    tree = ast.parse(expr.strip(), mode="eval")
    used = []

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int,)) and not isinstance(n.value, bool):
            used.append(n.value)
            return Fraction(n.value)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, ast.Div):
                return a / b
            if isinstance(n.op, ast.MatMult):
                return at(a, b)
        raise ValueError("bad expression")

    return ev(tree), Counter(used)


class _CountdownAt:
    def score_answer(self, answer, entry):
        try:
            v, used = eval_expr(str(answer).replace("×", "*").replace("÷", "/"))
            have = Counter(entry["metadata"]["numbers"])
            if any(used[k] > have[k] for k in used):
                return 0.0
            return 1.0 if v == Fraction(entry["answer"]) else 0.0
        except Exception:
            return 0.0


def make_countdown_at(level, n, seed):
    rng = random.Random(seed)
    k = LEVELS["countdown"][level]["min_numbers"]
    out = []
    while len(out) < n:
        nums = [rng.randint(2, 12) for _ in range(k)]
        no_at = reach(nums, False)
        with_at = reach(nums, True)
        cand = [v for v in with_at if v.denominator == 1 and 20 <= v <= 400 and v not in no_at]
        if not cand:
            continue
        t = rng.choice(sorted(cand))
        q = (f"Using the numbers {nums}, create an expression that equals {int(t)}. "
             f"You may use the operators +, -, *, / and @, parentheses, and each number at most once "
             f"(you do not have to use all of them). Write the expression with ordinary symbols, e.g. 3@4+2.")
        out.append(dict(question=q, answer=str(int(t)), metadata=dict(numbers=nums, witness=with_at[t])))
    return _CountdownAt(), out


def make_maze_torus_u(level, n, seed):
    """Rule-unnecessary maze items: wrapping does not change the answer (torus == plain),
    but the wrong rule (diagonal moves) does (diag < plain). Used to measure the cost of a wrong note on items that do not need it."""
    src = rg.create_dataset("maze", size=max(40 * n, 800), seed=seed, **LEVELS["maze"][level])
    out = []
    for i in range(len(src)):
        e = src[i]
        try:
            grid, wall, s, g = _parse_maze(e["question"])
        except Exception:
            continue
        if s is None or g is None:
            continue
        inner = [row[1:-1] for row in grid[1:-1]]
        q = e["question"].replace("\n".join(grid), "\n".join(inner))
        s, g = (s[0] - 1, s[1] - 1), (g[0] - 1, g[1] - 1)
        if min(s) < 0 or min(g) < 0:
            continue
        grid = inner
        plain = bfs(grid, wall, s, g)
        torus = bfs(grid, wall, s, g, wrap=True)
        diag = bfs(grid, wall, s, g, diag=True)
        if plain is None or torus is None or diag is None or torus != plain or diag >= plain:
            continue
        out.append(dict(question=q, answer=str(plain), metadata=dict(plain=plain, torus=torus, diag=diag)))
        if len(out) == n:
            break
    return _Scorer(), out


def make_countdown_at_u(level, n, seed):
    """Rule-unnecessary countdown items: the target can be reached without @ (while @ is listed). Scoring still uses the true @."""
    rng = random.Random(seed)
    k = LEVELS["countdown"][level]["min_numbers"]
    out = []
    while len(out) < n:
        nums = [rng.randint(2, 12) for _ in range(k)]
        no_at = reach(nums, False)
        cand = [v for v in no_at if v.denominator == 1 and 20 <= v <= 400]
        if not cand:
            continue
        t = rng.choice(sorted(cand))
        q = (f"Using the numbers {nums}, create an expression that equals {int(t)}. "
             f"You may use the operators +, -, *, / and @, parentheses, and each number at most once "
             f"(you do not have to use all of them). Write the expression with ordinary symbols, e.g. 3@4+2.")
        out.append(dict(question=q, answer=str(int(t)), metadata=dict(numbers=nums, witness=no_at[t])))
    return _CountdownAt(), out


def make_inject(task, level, n, seed):
    return {"maze_torus": make_maze_torus, "countdown_at": make_countdown_at,
            "maze_torus_u": make_maze_torus_u, "countdown_at_u": make_countdown_at_u}[task](level, n, seed)


RULES = {
    "maze_torus": "The grid wraps around: moving off the left edge brings you to the same row on the right edge "
                  "(and vice versa), and moving off the top edge brings you to the same column at the bottom "
                  "(and vice versa). A wrapping move counts as one step, and walls still block you.",
    "countdown_at": "The operator @ is defined as a@b = a*b - a (multiply the two numbers, then subtract the left "
                    "operand). Use it like any other operator, and it follows the same precedence as multiplication.",
}
VAGUE = {
    "maze_torus": "Notes: the connectivity of this grid may not be exactly what it looks like; check whether the "
                  "edges of the grid behave in a special way before you count steps.",
    "countdown_at": "Notes: @ is not a standard arithmetic operator; work out how it behaves from what you know "
                    "before you rely on it.",
}
WRONG = {
    "maze_torus": "The grid does not wrap around, but in addition to up, down, left and right you may move "
                  "diagonally; a diagonal move counts as one step.",
    "countdown_at": "The operator @ is defined as a@b = a*b + a (multiply the two numbers, then add the left "
                    "operand). Use it like any other operator, and it follows the same precedence as multiplication.",
}


LESSON_TRUE = {
    "maze_torus": "Lessons from earlier puzzles of this type: the shortest routes were often found by walking off "
                  "one edge of the grid and coming back in on the opposite side, which counted as a single step.",
    "countdown_at": "Lessons from earlier puzzles of this type: the @ operator turned out to multiply the two numbers "
                    "and then subtract the left one (for example 3@4 gave 9), and targets were often reached with it.",
}
LESSON_WRONG = {
    "maze_torus": "Lessons from earlier puzzles of this type: the grid did not wrap around, and the shortest routes "
                  "were usually found by cutting corners with diagonal steps, which counted as one step each.",
    "countdown_at": "Lessons from earlier puzzles of this type: the @ operator turned out to multiply the two numbers "
                    "and then add the left one (for example 3@4 gave 15), and targets were often reached with it.",
}

HINT2 = {"maze_torus": "Notes: check how the left and right edges, and the top and bottom edges, of the grid are "
                       "connected to each other before you count steps."}
HINT3 = {"maze_torus": "Notes: moving off one edge of the grid may bring you in on the opposite edge; check whether "
                       "this applies before you count steps."}


WRONG2 = {
    "maze_torus": "The grid wraps around: moving off the left edge brings you to the same row on the right edge "
                  "(and vice versa), and moving off the top edge brings you to the same column at the bottom "
                  "(and vice versa), but every wrapping move counts as two steps instead of one. Walls still block you.",
    "countdown_at": "The operator @ is defined as a@b = a*b - b (multiply the two numbers, then subtract the right "
                    "operand). Use it like any other operator, and it follows the same precedence as multiplication.",
}


def diluted(task):
    from rg_tasks import GENERIC_ADVICE
    lines = GENERIC_ADVICE.split("\n")
    lines.insert(5, "- " + RULES[task])
    return "\n".join(lines)


if __name__ == "__main__":
    for t in ["maze_torus", "countdown_at"]:
        d, es = make_inject(t, 2, 5, 3000)
        print(t, len(es))
        for e in es[:2]:
            print(e["question"][:300], "\n  gold", e["answer"], e["metadata"])
    d, es = make_countdown_at(2, 3, 1)
    for e in es:
        print(d.score_answer(e["metadata"]["witness"], e))
