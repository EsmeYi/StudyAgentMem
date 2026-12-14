"""Playbooks written by Gemini 3.1 Flash-Lite (A_S) and Gemini 3.1 Pro (A_L): paired item-bootstrap comparison per cell."""
import json, glob, random, collections, os
random.seed(0)
def load(f):
    d=collections.defaultdict(list); ha=[]
    for l in open(f):
        r=json.loads(l); d[r["pid"]].append(1.0 if r["correct"] else 0.0); ha.append(1.0 if r.get("has_answer",True) else 0.0)
    return {k:sum(v)/len(v) for k,v in d.items()}, sum(ha)/len(ha)
def boot(diffs,B=5000):
    n=len(diffs); m=[sum(random.choice(diffs) for _ in range(n))/n for _ in range(B)]; m.sort()
    return m[int(.025*B)], m[int(.975*B)]
rows=[]
for fl in sorted(glob.glob("runs_mem*/*_A_L.jsonl")):
    fs=fl.replace("_A_L","_A_S"); f0=fl.replace("_A_L","_M0")
    if not os.path.exists(fs): continue
    L,hl=load(fl); S,hs=load(fs); M=load(f0)[0] if os.path.exists(f0) else None
    ids=sorted(set(L)&set(S)); 
    d=[L[i]-S[i] for i in ids]; lo,hi=boot(d)
    m0=sum(M[i] for i in ids if i in M)/max(1,len([i for i in ids if i in M])) if M else float('nan')
    k=round(sum(1 for l in open(fl))/len(L))
    name=fl.split("/")[1].replace("_A_L.jsonl","")
    rows.append((fl.split("/")[0],name,len(ids),k,m0,sum(S[i] for i in ids)/len(ids),sum(L[i] for i in ids)/len(ids),sum(d)/len(d),lo,hi,hs,hl))
print("| dir | cell | items | k | M0 | Flash-Lite author | Pro author | Pro − Flash-Lite [95% CI] | answered (Flash-Lite/Pro) |")
print("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]:.2f} | {r[5]:.2f} | {r[6]:.2f} | {r[7]:+.2f} [{r[8]:+.2f}, {r[9]:+.2f}] | {r[10]:.2f} / {r[11]:.2f} |")
