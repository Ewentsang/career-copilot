import urllib.request, json, re, html, os
from concurrent.futures import ThreadPoolExecutor

UA={"User-Agent":"Mozilla/5.0 (research)"}
import subprocess
def get(url,timeout=60):
    last=None
    for attempt in range(3):
        p=subprocess.run(["curl","-s","--compressed","--max-time",str(timeout),
            "-A","Mozilla/5.0 (research)",url],capture_output=True)
        if p.returncode==0 and p.stdout:
            return p.stdout
        last=p.stderr.decode()[:80]
    raise RuntimeError(last or "curl failed")

def strip_html(s):
    if not s: return ""
    s=html.unescape(s)
    s=re.sub(r"<[^>]+>"," ",s)
    return re.sub(r"[ \t]*\n[ \t\n]*","\n",re.sub(r"[ \t]+"," ",s)).strip()

def is_pm(title):
    t=title.lower()
    return ("product manager" in t) or ("product management" in t)

# (name, ats, slug)
TARGETS=[
    ("OpenAI","ashby","openai"),("Anthropic","greenhouse","anthropic"),
    ("Scale AI","greenhouse","scaleai"),("Perplexity","ashby","perplexity"),
    ("Cohere","ashby","cohere"),("Mistral","lever","mistral"),
    ("Databricks","greenhouse","databricks"),("Notion","ashby","notion"),
    ("Figma","greenhouse","figma"),("Stripe","greenhouse","stripe"),
    ("Airbnb","greenhouse","airbnb"),("Coinbase","greenhouse","coinbase"),
    ("Reddit","greenhouse","reddit"),("Discord","greenhouse","discord"),
    ("Ramp","ashby","ramp"),("Cursor","ashby","cursor"),
    ("ElevenLabs","ashby","elevenlabs"),("Glean","greenhouse","gleanwork"),
    ("Harvey","ashby","harvey"),("Character.AI","ashby","character"),
]

def fetch(t):
    name,ats,slug=t
    out=[]
    try:
        if ats=="ashby":
            data=json.loads(get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}"))
            for j in data.get("jobs",[]):
                if not is_pm(j.get("title","")): continue
                out.append(dict(company=name,title=j["title"],
                    body=(j.get("descriptionPlain") or "").strip(),
                    date=(j.get("publishedAt") or "")[:10],
                    location=j.get("location") or "",
                    url=j.get("jobUrl") or ""))
        elif ats=="greenhouse":
            data=json.loads(get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"))
            for j in data.get("jobs",[]):
                if not is_pm(j.get("title","")): continue
                out.append(dict(company=name,title=j["title"],
                    body=strip_html(j.get("content","")),
                    date=(j.get("first_published") or j.get("updated_at") or "")[:10],
                    location=(j.get("location") or {}).get("name",""),
                    url=j.get("absolute_url") or ""))
        elif ats=="lever":
            data=json.loads(get(f"https://api.lever.co/v0/postings/{slug}?mode=json"))
            for j in data:
                if not is_pm(j.get("text","")): continue
                ts=j.get("createdAt")
                date=""
                if ts:
                    import datetime
                    date=datetime.datetime.utcfromtimestamp(ts/1000).strftime("%Y-%m-%d")
                out.append(dict(company=name,title=j["text"],
                    body=strip_html(j.get("description","")),
                    date=date,
                    location=(j.get("categories") or {}).get("location",""),
                    url=j.get("hostedUrl") or ""))
    except Exception as e:
        return name,[],str(e)
    return name,out,None

rows=[]
print(f"{'Company':<15}PM/AI-PM roles")
print("-"*32)
with ThreadPoolExecutor(max_workers=4) as ex:
    for name,out,err in ex.map(fetch,TARGETS):
        if err: print(f"{name:<15}ERROR: {err[:40]}")
        else:
            print(f"{name:<15}{len(out)}")
            rows.extend(out)

_RAW=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),"data","raw")
os.makedirs(_RAW,exist_ok=True)
with open(os.path.join(_RAW,"jds.jsonl"),"w") as f:
    for r in rows:
        f.write(json.dumps(r,ensure_ascii=False)+"\n")

dates=sorted(d for d in (r["date"] for r in rows) if d)
print("-"*32)
print(f"TOTAL: {len(rows)} JDs saved -> data/jds.jsonl")
if dates: print(f"Date range: {dates[0]} .. {dates[-1]}")
avg=sum(len(r['body']) for r in rows)/max(len(rows),1)
print(f"Avg JD body length: {avg:.0f} chars")
