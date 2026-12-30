"""ARCHIVED EXPLORATORY DRAFT — SUPERSEDED BY search2.py AND queries.json.

Retained solely for historical provenance. The published PRISMA 2020 search
reported in the manuscript (Table 1, 767 identified records) was executed using
`search2.py` with the exact queries and arXiv Boolean equations in `queries.json`.
"""
import json, time, urllib.request, urllib.parse, sys, os, re
import xml.etree.ElementTree as ET
OUT = r"D:\tmp\prisma-busqueda-articulo-fs\raw"
UA = {"User-Agent": "prisma-literature-search/1.0"}
N = 20
Q = {
 "A1":"file system performance benchmark ext4 XFS Btrfs",
 "A2":"small file metadata performance file system",
 "A3":"NTFS file system performance",
 "A4":"ReFS resilient file system",
 "A5":"copy-on-write file system performance",
 "A6":"file system aging",
 "B1":"Windows Subsystem for Linux performance",
 "B2":"WSL2 file system 9P",
 "B3":"antivirus overhead file system performance",
 "B4":"APFS Apple file system performance",
 "C1":"npm dependency node_modules",
 "C2":"package manager performance JavaScript",
 "C3":"software build performance file system",
 "C4":"git performance large repositories monorepo",
 "D1":"LLM coding agents software engineering",
 "D2":"SWE-agent agent-computer interface",
 "D3":"OpenHands software development agents",
 "D4":"SWE-bench",
 "D5":"agentic software development environment",
 "D6":"sandbox execution environment LLM agents",
 "D7":"parallel coding agents git worktree",
 "D8":"terminal benchmark shell agents tool use",
}
def get(url, tries=6):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:
            time.sleep(3*(i+1))
    return None
log=[]
for k,q in Q.items():
    rec={"id":k,"query":q}
    # OpenAlex
    u="https://api.openalex.org/works?"+urllib.parse.urlencode({"search":q,"filter":"from_publication_date:2018-01-01","per-page":N})
    b=get(u); d=json.loads(b) if b else {}
    rec["openalex_url"]=u; rec["openalex_total"]=d.get("meta",{}).get("count")
    oa=[{"title":w.get("title"),"year":w.get("publication_year"),"doi":(w.get("doi") or "").replace("https://doi.org/",""),"venue":((w.get("primary_location") or {}).get("source") or {}).get("display_name"),"type":w.get("type"),"lang":w.get("language"),"cites":w.get("cited_by_count")} for w in d.get("results",[])]
    json.dump(oa,open(f"{OUT}\{k}_openalex.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    rec["openalex_n"]=len(oa)
    # arXiv
    terms=" AND ".join("all:"+t for t in q.split())
    u="http://export.arxiv.org/api/query?"+urllib.parse.urlencode({"search_query":terms,"start":0,"max_results":N,"sortBy":"relevance"})
    b=get(u); ax=[]; tot=None
    if b:
        root=ET.fromstring(b); ns={"a":"http://www.w3.org/2005/Atom","o":"http://a9.com/-/spec/opensearch/1.1/"}
        t=root.find("o:totalResults",ns); tot=int(t.text) if t is not None else None
        for e in root.findall("a:entry",ns):
            ax.append({"title":" ".join(e.find("a:title",ns).text.split()),"arxiv":e.find("a:id",ns).text.split("/abs/")[-1],"year":int(e.find("a:published",ns).text[:4]),"summary":" ".join(e.find("a:summary",ns).text.split())})
    rec["arxiv_url"]=u; rec["arxiv_total"]=tot; rec["arxiv_n"]=len(ax)
    json.dump(ax,open(f"{OUT}\{k}_arxiv.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    time.sleep(3)
    # Semantic Scholar
    u="https://api.semanticscholar.org/graph/v1/paper/search?"+urllib.parse.urlencode({"query":q,"year":"2018-","limit":N,"fields":"title,year,externalIds,venue,abstract,citationCount"})
    b=get(u,tries=8); d=json.loads(b) if b else {}
    ss=[{"title":p.get("title"),"year":p.get("year"),"doi":(p.get("externalIds") or {}).get("DOI"),"arxiv":(p.get("externalIds") or {}).get("ArXiv"),"venue":p.get("venue"),"cites":p.get("citationCount"),"abstract":p.get("abstract")} for p in d.get("data",[])]
    rec["s2_url"]=u; rec["s2_total"]=d.get("total"); rec["s2_n"]=len(ss)
    json.dump(ss,open(f"{OUT}\{k}_s2.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(k, rec["openalex_total"], rec["openalex_n"], rec["arxiv_total"], rec["arxiv_n"], rec["s2_total"], rec["s2_n"], flush=True)
    log.append(rec); time.sleep(2)
json.dump(log,open(OUT+"\..\search_log.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
