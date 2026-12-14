"""ALFWorld notes: a hand-written expert produces reference trajectories on training games (train split), and an author model distils them into one playbook per task type.
The expert trajectories use the correct command syntax (move X to Y, etc.), so the playbook can carry syntax the model cannot guess."""
import argparse, json
from alfworld_agent import Env, TYPES
from llm import chat_many

DISTILL = ("Below are {n} successful episodes of a household text environment, all of the same task type "
           "({tt}). Each shows the task, then the actions taken and what the environment answered.\n\n{eps}\n\n"
           "Write a playbook of at most 8 short, general bullet points that would help another agent solve tasks of "
           "this type. Base every bullet on what the episodes actually show (including the exact command forms that "
           "were accepted by the environment). Do not mention these particular objects or rooms. "
           "Output only the bullet list, each line starting with '- '.")


def fmt_episode(first, goal, traj, k):
    lines = [f"Episode {k}", f"Task: {goal}"]
    for a, o in traj:
        lines.append(f"> {a}\n{o[:140].strip()}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-type", type=int, default=8)
    ap.add_argument("--author", default="actor_l")
    a = ap.parse_args()
    env = Env()
    games = env.call(cmd="list", split="train")["games"]
    out = {}
    for tt in TYPES:
        pool = [g for g in games if g["type"] == tt]
        step = max(1, len(pool) // a.per_type)
        picks = pool[::step][:a.per_type]
        eps = []
        for k, g in enumerate(picks, 1):
            r = env.call(cmd="expert", game=g["path"])
            if not r["won"]: continue
            goal = r["first"].split("Your task is to:")[-1].strip()
            eps.append(fmt_episode(r["first"], goal, r["traj"], k))
        json.dump(eps, open(f"mem/alfworld/expert_{tt}.json", "w"), ensure_ascii=False)
        prompt = DISTILL.format(n=len(eps), tt=tt.replace("_", " "), eps="\n\n".join(eps))
        o = chat_many([dict(model_key=a.author, messages=[{"role": "user", "content": prompt}], temperature=0.2,
                            max_tokens=700, idx=0)])[0]
        out[tt] = o["text"].strip()
        print(f"== {tt}: {len(eps)} expert episodes, prompt tokens {o['in_tok']}\n{out[tt]}\n", flush=True)
    json.dump({"author": a.author, "per_type": a.per_type, "playbooks": out}, open("mem/alfworld/playbooks_expert.json", "w"),
              ensure_ascii=False, indent=1)
    env.close()


if __name__ == "__main__":
    main()
