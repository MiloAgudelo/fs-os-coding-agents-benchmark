import json,glob,os,re,sys
sys.stdout.reconfigure(encoding="utf-8")
R=r"D:\tmp\prisma-busqueda-articulo-fs\raw"
Q=json.load(open(r"D:\tmp\prisma-busqueda-articulo-fs\scripts\queries.json",encoding="utf-8"))
recs=[]; per={}
s2log={}
for line in open(r"D:\tmp\prisma-busqueda-articulo-fs\log_s2.txt",encoding="utf-8"):
    p=line.split()
    if p and p[0]=="s2": s2log[p[1]]=p[2]
for k in Q:
    for e in ["openalex","arxiv","s2"]:
        f=os.path.join(R,f"{k}_{e}.json")
        if e=="s2" and k not in s2log: per[(k,e)]=None; continue
        rs=json.load(open(f,encoding="utf-8")) if os.path.exists(f) else []
        per[(k,e)]=len(rs)
        for r in rs: r["_src"]=e; r["_q"]=k; recs.append(r)
def norm_t(t): return re.sub(r"[^a-z0-9]","",(t or "").lower())
def keys(r):
    ks=[]
    d=(r.get("doi") or "").lower()
    if d.startswith("10.48550/arxiv."): ks.append("ax:"+d.split("arxiv.")[1])
    elif d: ks.append("doi:"+d)
    a=r.get("arxiv")
    if a: ks.append("ax:"+re.sub(r"v\d+$","",a.split("/")[-1] if "/" not in a or a.count("/")==0 else a))
    t=norm_t(r.get("title"))
    if t: ks.append("t:"+t)
    return ks
parent=list(range(len(recs)))
def find(i):
    while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
    return i
seen={}
for i,r in enumerate(recs):
    for k in keys(r):
        if k in seen: parent[find(i)]=find(seen[k])
        else: seen[k]=i
groups={}
for i in range(len(recs)): groups.setdefault(find(i),[]).append(i)
uniq=[[recs[i] for i in g] for g in groups.values()]
ident=len(recs)
print("identified total",ident)
for e in ["openalex","arxiv","s2"]: print(e, sum(v for (k,ee),v in per.items() if ee==e and v))
print("duplicates removed",ident-len(uniq),"unique",len(uniq))
# screening reasons (automatic, recorded)
def year(g): 
    ys=[r.get("year") for r in g if r.get("year")]; return min(ys) if ys else None
def has_id(g): return any((r.get("doi") or r.get("arxiv")) for r in g)
def lang(g):
    ls=[r.get("lang") for r in g if r.get("lang")]; return ls[0] if ls else "en"
def nonacad(g):
    for r in g:
        d=(r.get("doi") or "").lower()
        if d.startswith("10.5281/zenodo") : return True
        if (r.get("type") or "") in ("book","book-chapter","dataset","dissertation","other","paratext"): return True
    return False
shortlist=set(l.strip().split("|")[2].lower() for l in open(r"D:\tmp\prisma-busqueda-articulo-fs\scripts\cands.txt"))
alias={"10.1007/s10664-024-10497-x":"2405.00796","2505.04834":"10.1007/s10664-025-10789-w","10.52202/079017-1601":"2405.15793"}
def in_short(g):
    for r in g:
        for k in keys(r):
            v=k.split(":",1)[1]
            if v in shortlist: return True
    return False
cnt={"E3 anterior a 2015":0,"E2 sin identificador verificable (DOI/arXiv)":0,"E4 idioma distinto de inglés/español":0,"E5 no académico (dataset, libro, tesis, repositorio)":0,"E1 fuera de tema (título/resumen)":0}
assessed=0
rows=[]
for g in uniq:
    y=year(g)
    if in_short(g): assessed+=1; rows.append((g[0].get("title"),"evaluado")); continue
    if y and y<2015: r="E3 anterior a 2015"
    elif not has_id(g): r="E2 sin identificador verificable (DOI/arXiv)"
    elif lang(g) not in ("en","es"): r="E4 idioma distinto de inglés/español"
    elif nonacad(g): r="E5 no académico (dataset, libro, tesis, repositorio)"
    else: r="E1 fuera de tema (título/resumen)"
    cnt[r]+=1; rows.append((g[0].get("title"),r))
print("screened",len(uniq)); print(json.dumps(cnt,ensure_ascii=False,indent=1)); print("assessed (eligibility)",assessed)
json.dump({"per_query":{f"{k}|{e}":v for (k,e),v in per.items()},"s2_status":s2log,"identified":ident,"unique":len(uniq),"excluded_screening":cnt,"assessed":assessed},open(r"D:\tmp\prisma-busqueda-articulo-fs\prisma_counts.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
with open(r"D:\tmp\prisma-busqueda-articulo-fs\cribado_registros.tsv","w",encoding="utf-8") as f:
    for t,r in rows: f.write(f"{t}\t{r}\n")
for k in Q: print(k, per[(k,"openalex")], per[(k,"arxiv")], per[(k,"s2")], s2log.get(k))
