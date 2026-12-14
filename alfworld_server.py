"""ALFWorld text-environment server (runs in an x86_64 Python 3.10 conda env `alfw`).
Protocol: one JSON object per line.  {"cmd":"list","split":"valid_unseen"}  {"cmd":"reset","game":path}  {"cmd":"step","action":str}"""
import glob, json, os, sys
import textworld
from alfworld.agents.environment.alfred_tw_env import AlfredDemangler, AlfredInfos, AlfredExpert, AlfredExpertType

ROOT = os.environ.get("ALFWORLD_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "alfworld_data"))
INFOS = textworld.EnvInfos(won=True, admissible_commands=True, extras=["gamefile"])
env = None


def task_type(path):
    return os.path.basename(os.path.dirname(os.path.dirname(path))).split("-")[0]


def out(o):
    sys.stdout.write(json.dumps(o) + "\n"); sys.stdout.flush()


for line in sys.stdin:
    req = json.loads(line)
    try:
        if req["cmd"] == "list":
            games = sorted(glob.glob(os.path.join(ROOT, "json_2.1.1", req["split"], "*", "*", "game.tw-pddl")))
            games = [g for g in games if "movable" not in g and "Sliced" not in g]
            out({"games": [{"path": g, "type": task_type(g)} for g in games]})
        elif req["cmd"] == "reset":
            if env is not None:
                env.close()
            env = textworld.start(req["game"], INFOS, wrappers=[AlfredDemangler(shuffle=False), AlfredInfos])
            st = env.reset()
            out({"obs": st.feedback, "admissible": list(st.admissible_commands), "won": bool(st.won)})
        elif req["cmd"] == "expert":
            xinfos = textworld.EnvInfos(won=True, admissible_commands=True, extras=["gamefile", "expert_plan"])
            xenv = textworld.start(req["game"], xinfos, wrappers=[AlfredDemangler(shuffle=False), AlfredInfos, AlfredExpert(AlfredExpertType.HANDCODED)])
            st = xenv.reset(); traj = []; done = False
            first = st.feedback
            for _ in range(req.get("max_steps", 60)):
                act = st["extra.expert_plan"][0]
                st, r, done = xenv.step(act)
                traj.append([act, st.feedback])
                if done or st.won: break
            xenv.close()
            out({"first": first, "traj": traj, "won": bool(st.won)})
        elif req["cmd"] == "step":
            st, r, done = env.step(req["action"])
            out({"obs": st.feedback, "reward": r, "done": bool(done), "won": bool(st.won), "admissible": list(st.admissible_commands)})
        elif req["cmd"] == "quit":
            break
    except Exception as e:
        out({"error": repr(e)})
