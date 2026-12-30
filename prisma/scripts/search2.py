"""Replicable PRISMA 2020 search runner (OpenAlex, arXiv, Semantic Scholar).

Usage:
    python prisma/scripts/search2.py openalex
    python prisma/scripts/search2.py arxiv
    python prisma/scripts/search2.py s2
"""
import json, time, urllib.request, urllib.parse, sys, os
import xml.etree.ElementTree as ET
from pathlib import Path

PRISMA_DIR = Path(__file__).resolve().parent.parent
OUT = PRISMA_DIR / "raw"
OUT.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "prisma-literature-search/1.0"}
N = 20
Q = json.load(open(Path(__file__).resolve().parent / "queries.json", encoding="utf-8"))
eng = sys.argv[1]
def get(url, tries=4, base=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            sys.stderr.write(f"{url[:80]} {e}\n"); time.sleep(base*(i+1))
    return None
def inv(ii):
    if not ii: return None
    pos=[]
    for w,ps in ii.items():
        for p in ps: pos.append((p,w))
    return " ".join(w for p,w in sorted(pos))
log=[]
for k,qd in Q.items():
    rec={"id":k}
    if eng=="openalex":
        q=qd["general"]
        u="https://api.openalex.org/works?"+urllib.parse.urlencode({"search":q,"filter":"from_publication_date:2018-01-01","per-page":N})
        b=get(u); d=json.loads(b) if b else {}
        res=[{"title":w.get("title"),"year":w.get("publication_year"),"doi":(w.get("doi") or "").replace("https://doi.org/","") or None,"arxiv":None,"venue":((w.get("primary_location") or {}).get("source") or {}).get("display_name"),"type":w.get("type"),"lang":w.get("language"),"cites":w.get("cited_by_count"),"abstract":inv(w.get("abstract_inverted_index"))} for w in d.get("results",[])]
        tot=d.get("meta",{}).get("count")
    elif eng=="arxiv":
        q=qd["arxiv"]
        u="http://export.arxiv.org/api/query?"+urllib.parse.urlencode({"search_query":q,"start":0,"max_results":N,"sortBy":"relevance"})
        b=get(u); res=[]; tot=None
        if b:
            root=ET.fromstring(b); ns={"a":"http://www.w3.org/2005/Atom","o":"http://a9.com/-/spec/opensearch/1.1/"}
            t=root.find("o:totalResults",ns); tot=int(t.text) if t is not None else None
            for e in root.findall("a:entry",ns):
                res.append({"title":" ".join(e.find("a:title",ns).text.split()),"arxiv":e.find("a:id",ns).text.split("/abs/")[-1],"doi":None,"year":int(e.find("a:published",ns).text[:4]),"abstract":" ".join(e.find("a:summary",ns).text.split())})
        time.sleep(3.5)
    else:
        q=qd["general"]
        u="https://api.semanticscholar.org/graph/v1/paper/search?"+urllib.parse.urlencode({"query":q,"year":"2018-","limit":N,"fields":"title,year,externalIds,venue,abstract,citationCount"})
        b=get(u,tries=5,base=5); d=json.loads(b) if b else {}
        res=[{"title":p.get("title"),"year":p.get("year"),"doi":(p.get("externalIds") or {}).get("DOI"),"arxiv":(p.get("externalIds") or {}).get("ArXiv"),"venue":p.get("venue"),"cites":p.get("citationCount"),"abstract":p.get("abstract")} for p in d.get("data",[])]
        tot=d.get("total") if b else "ERROR"
        time.sleep(4)
    rec.update({"query":q,"url":u,"total":tot,"retrieved":len(res)})
    json.dump(res,open(os.path.join(OUT,f"{k}_{eng}.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(eng,k,tot,len(res),flush=True); log.append(rec)
json.dump(log,open(os.path.join(OUT,f"log_{eng}.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
