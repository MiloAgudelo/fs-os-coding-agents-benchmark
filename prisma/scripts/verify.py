import json,urllib.request,urllib.parse,time,sys
import xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"prisma-literature-search/1.0"}
def get(u):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as r: return r.status,r.read()
        except urllib.error.HTTPError as e:
            if e.code==404: return 404,None
            time.sleep(3)
        except Exception as e: time.sleep(3)
    return None,None
out=[]
for line in open(sys.argv[1]):
    cl,kind,i=line.strip().split("|")
    rec={"cluster":cl,"kind":kind,"id":i}
    if kind=="doi":
        st,b=get("https://api.crossref.org/works/"+urllib.parse.quote(i))
        rec["status"]=st
        if b:
            m=json.loads(b)["message"]
            rec.update({"title":(m.get("title") or [""])[0],"authors":[(a.get("given","")+" "+a.get("family","")).strip() or a.get("name","") for a in m.get("author",[])],
              "venue":(m.get("container-title") or [""])[0],"volume":m.get("volume"),"issue":m.get("issue"),"page":m.get("page"),"article":m.get("article-number"),
              "year":(m.get("issued",{}).get("date-parts") or [[None]])[0][0],"type":m.get("type"),"publisher":m.get("publisher"),"abstract":m.get("abstract")})
    else:
        st,b=get("http://export.arxiv.org/api/query?id_list="+i)
        rec["status"]=st
        if b:
            ns={"a":"http://www.w3.org/2005/Atom","x":"http://arxiv.org/schemas/atom"}
            e=ET.fromstring(b).find("a:entry",ns)
            if e is not None and e.find("a:title",ns) is not None:
                rec.update({"title":" ".join(e.find("a:title",ns).text.split()),"authors":[a.find("a:name",ns).text for a in e.findall("a:author",ns)],
                  "year":int(e.find("a:published",ns).text[:4]),"published":e.find("a:published",ns).text[:10],"abstract":" ".join(e.find("a:summary",ns).text.split()),
                  "journal_ref":(e.find("x:journal_ref",ns).text if e.find("x:journal_ref",ns) is not None else None),"arxiv_doi":(e.find("x:doi",ns).text if e.find("x:doi",ns) is not None else None),
                  "comment":(e.find("x:comment",ns).text if e.find("x:comment",ns) is not None else None)})
            else: rec["status"]="notfound"
        time.sleep(3)
    print(cl,i,rec.get("status"),(rec.get("title") or "")[:80],flush=True)
    out.append(rec)
json.dump(out,open(sys.argv[2],"w",encoding="utf-8"),ensure_ascii=False,indent=1)
