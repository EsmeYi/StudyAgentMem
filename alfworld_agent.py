"""A thin ReAct-style agent for text ALFWorld (one LLM call per step, full history in the prompt).
The environment runs in a subprocess (conda env `alfw`, see alfworld_server.py); LLM calls go through llm.py (cached).
The memory note is placed before the task description, as in run_mem.py."""
import argparse, json, os, re, subprocess, time
from llm import chat_many

ENV_PY = os.path.expanduser("~/anaconda3/envs/alfw/bin/python")
HERE = os.path.dirname(os.path.abspath(__file__))
TYPES = ["pick_and_place_simple", "look_at_obj_in_light", "pick_clean_then_place_in_recep",
         "pick_heat_then_place_in_recep", "pick_cool_then_place_in_recep", "pick_two_obj_and_place"]

INSTR = ("You are an agent in a household text environment. Complete the task by issuing one action per turn.\n"
         "Reply with a short thought and then one line of the form:\nAction: <command>\n"
         "Issue exactly one command per turn. The environment answers with what you observe.")
TEMPLATES = ("\nValid command forms: go to <receptacle>; open <receptacle>; close <receptacle>; "
             "take <object> from <receptacle>; move <object> to <receptacle>; use <object>; "
             "clean <object> with <receptacle>; heat <object> with <receptacle>; cool <object> with <receptacle>; "
             "examine <object>; look; inventory.")


LITERAL = (" Write commands exactly as shown, including the literal text 'in/on' in the put command "
           "(for example: put mug 1 in/on desk 1).")


class Env:
    def __init__(self):
        e = dict(os.environ, ALFWORLD_DATA=os.path.join(HERE, "alfworld_data"))
        self.p = subprocess.Popen([ENV_PY, os.path.join(HERE, "alfworld_server.py")], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, env=e, bufsize=1)

    def call(self, **req):
        self.p.stdin.write(json.dumps(req) + "\n"); self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if "error" in r: raise RuntimeError(r["error"])
        return r

    def close(self):
        try: self.p.stdin.write(json.dumps({"cmd": "quit"}) + "\n"); self.p.stdin.flush()
        except Exception: pass


HEAD = ("Notes from previous experience with this type of task follow. They may or may not be correct or "
        "relevant; use your own judgment.\n\n")
GENERIC = """Notes for solving household tasks:
- Read the task statement carefully and restate to yourself what has to be achieved before acting.
- Keep track of what you have already seen and what you are carrying, so that you do not repeat yourself.
- Break the task into smaller steps and complete them one at a time.
- If an action does not work, think about why before trying something different.
- Before finishing, check that every part of the task has been done.
- Stay patient and systematic: careful work is more reliable than quick guesses."""


VAGUE = ("Notes: this environment may not accept every command phrasing you would expect; check which command "
         "forms work before relying on them.")


def corrupt_syntax(text):
    """Rewrite the command syntax in a playbook into forms the environment rejects: move X to Y -> put X in/on Y; take X from Y -> pick up X from Y."""
    t = re.sub(r"`move ([^`]*?) to ([^`]*?)`", r"`put \1 in/on \2`", text)
    t = re.sub(r"`take ([^`]*?) from ([^`]*?)`", r"`pick up \1 from \2`", t)
    return t


def memory_for(kind, ttype, pbs):
    if kind == "none": return None
    if kind == "generic": return HEAD + GENERIC
    if kind == "vague": return HEAD + VAGUE
    if kind == "pb": return HEAD + pbs[ttype]
    if kind == "pb_syntaxwrong": return HEAD + corrupt_syntax(pbs[ttype])
    if kind == "pb_wrong": return HEAD + pbs[TYPES[(TYPES.index(ttype) + 1) % len(TYPES)]]
    raise ValueError(kind)


def parse_action(text):
    m = re.findall(r"(?im)^\s*\**action\**\s*:\s*(.+?)\s*$", text)
    if m: return m[-1].strip().strip("`*").lower().rstrip("."), True
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    return (lines[-1].lower().strip("`*.") if lines else "look"), False


def pick_games(games, per_type, offset=0):
    by = {t: [g for g in games if g["type"] == t] for t in TYPES}
    out = []
    for t in TYPES:
        out += by[t][offset:offset + per_type]
    return out


def run_episode(env, game, actor, memory, max_steps, templates, temperature, max_tokens, literal=False):
    st = env.call(cmd="reset", game=game["path"])
    goal = re.search(r"Your task is to:\s*(.+)", st["obs"]).group(1).strip()
    header = INSTR + (TEMPLATES if templates else "") + (LITERAL if literal else "")
    if memory: header = memory.strip() + "\n\n" + header
    hist, steps, parse_fail, invalid, won, in_tok, out_tok = [], 0, 0, 0, False, 0, 0
    obs = st["obs"]
    first = obs.split("Your task is to:")[0].replace("-= Welcome to TextWorld, ALFRED! =-", "").strip()
    transcript = f"{first}\n\nYour task is to: {goal}"
    for step in range(max_steps):
        body = header + "\n\n" + transcript + "\n\nWhat is your next action?"
        o = chat_many([dict(model_key=actor, messages=[{"role": "user", "content": body}],
                            temperature=temperature, max_tokens=max_tokens, idx=0)])[0]
        in_tok += o["in_tok"]; out_tok += o["out_tok"]
        action, ok = parse_action(o["text"])
        parse_fail += (not ok)
        r = env.call(cmd="step", action=action)
        steps += 1
        if "nothing happens" in r["obs"].lower(): invalid += 1
        transcript += f"\n> {action}\n{r['obs']}"
        hist.append((action, r["obs"][:80]))
        if r["won"] or r["done"]:
            won = bool(r["won"]); break
    return dict(game=game["path"], type=game["type"], goal=goal, won=won, steps=steps, parse_fail=parse_fail,
                invalid=invalid, in_tok=in_tok, out_tok=out_tok, hist=hist)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--actor", default="actor_s")
    ap.add_argument("--split", default="valid_unseen")
    ap.add_argument("--per-type", type=int, default=2)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--max-steps", type=int, default=40)
    ap.add_argument("--memory-file", default=None)
    ap.add_argument("--memory-kind", default="none", choices=["none", "generic", "vague", "pb", "pb_wrong", "pb_syntaxwrong"])
    ap.add_argument("--playbooks", default="mem/alfworld/playbooks_expert.json")
    ap.add_argument("--templates", action="store_true")
    ap.add_argument("--literal", action="store_true")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=300)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    memory_fixed = open(a.memory_file).read() if a.memory_file else None
    pbs = json.load(open(a.playbooks))["playbooks"] if a.memory_kind in ("pb", "pb_wrong", "pb_syntaxwrong") else None
    env = Env()
    games = pick_games(env.call(cmd="list", split=a.split)["games"], a.per_type, a.offset)
    print(len(games), "games", flush=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    res = []
    for i, g in enumerate(games):
        t = time.time()
        memory = memory_fixed or memory_for(a.memory_kind, g['type'], pbs)
        r = run_episode(env, g, a.actor, memory, a.max_steps, a.templates, a.temperature, a.max_tokens, a.literal)
        res.append(r)
        print(f"[{i+1}/{len(games)}] {g['type'][:22]:22s} won={r['won']} steps={r['steps']} pf={r['parse_fail']} inv={r['invalid']} "
              f"in={r['in_tok']} out={r['out_tok']} {time.time()-t:.0f}s", flush=True)
        with open(a.out, "w") as f:
            for x in res: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    env.close()
    n = len(res)
    print(f"success {sum(r['won'] for r in res)/n:.3f}  mean steps {sum(r['steps'] for r in res)/n:.1f}  "
          f"parse-fail/step {sum(r['parse_fail'] for r in res)/max(1,sum(r['steps'] for r in res)):.3f}  "
          f"invalid/step {sum(r['invalid'] for r in res)/max(1,sum(r['steps'] for r in res)):.3f}  "
          f"tokens in={sum(r['in_tok'] for r in res)} out={sum(r['out_tok'] for r in res)}")


if __name__ == "__main__":
    main()
