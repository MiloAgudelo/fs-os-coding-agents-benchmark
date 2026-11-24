import json,os,sys
sys.stdout.reconfigure(encoding="utf-8")
ks=sys.argv[1].split(",")
for k in ks:
    for e in ["openalex","arxiv","s2"]:
        p=f"{k}_{e}.json"
        if not os.path.exists(p): continue
        for i,r in enumerate(json.load(open(p,encoding="utf-8"))):
            print(f"{k}{e[0]}{i}|{r.get('year')}|{(r.get('title') or '')[:105]}|{r.get('doi') or r.get('arxiv')}|{(r.get('venue') or '')[:25]}")
