"""Grade generate-only CodeUpdateArena outputs locally (tests need the `cua` conda env).
Usage: python cua_regrade.py runs_cua/local_8b_default_M0_nec.jsonl ... (rewrites each file in place)."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
import run_cua as R

pool = {r["prog_syn_id"]: r for r in R.eligible()}
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda x: R.grade_row(pool[x["prog_syn_id"]], dict(text=x["text"], in_tok=x["in_tok"], out_tok=x["out_tok"]),
                                                x["cond"], x["actor"]), rows))
    with open(f, "w") as fh:
        for x in res:
            fh.write(json.dumps(x) + "\n")
    print(f, end=" "); R.report(res[0]["cond"], res)
