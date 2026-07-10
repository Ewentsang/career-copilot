import subprocess, json, re, urllib.parse
from concurrent.futures import ThreadPoolExecutor

def curl(url,timeout=25):
    for _ in range(3):
        p=subprocess.run(["curl","-s","--compressed","--max-time",str(timeout),url],capture_output=True)
        if p.returncode==0 and p.stdout: return p.stdout
    return b""

def q(params):
    return "https://careers.tencent.com/tencentcareer/api/post/Query?"+urllib.parse.urlencode(params)

# 1) 分页拉列表
ids=[]
page=1
while True:
    data=json.loads(curl(q({"keyword":"产品经理","pageIndex":page,"pageSize":10,"language":"zh-cn"})) or b"{}")
    posts=data.get("Data",{}).get("Posts") or []
    if not posts: break
    for p in posts:
        ids.append((p["PostId"],p["RecruitPostName"]))
    if page*10 >= data["Data"]["Count"]: break
    page+=1
# 去重 + 只留标题含"产品经理"
seen=set(); todo=[]
for pid,name in ids:
    if pid in seen: continue
    seen.add(pid)
    if "产品经理" in name: todo.append((pid,name))
print(f"列表拿到 {len(ids)} 条,去重后产品经理岗 {len(todo)} 个,拉详情...")

def dt(s):  # "2026年06月17日" -> 2026-06-17
    m=re.match(r"(\d{4})年(\d{2})月(\d{2})日",s or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""

def detail(item):
    pid,name=item
    url="https://careers.tencent.com/tencentcareer/api/post/ByPostId?"+urllib.parse.urlencode({"postId":pid,"language":"zh-cn"})
    d=json.loads(curl(url) or b"{}").get("Data") or {}
    if not d: return None
    body=("职责:\n"+(d.get("Responsibility") or "")+"\n\n要求:\n"+(d.get("Requirement") or "")).strip()
    return dict(company="腾讯",title=d.get("RecruitPostName",name),body=body,
        date=dt(d.get("LastUpdateTime","")),location=d.get("LocationName",""),
        url=d.get("PostURL",""),years=d.get("RequireWorkYearsName",""))

rows=[]
with ThreadPoolExecutor(max_workers=6) as ex:
    for r in ex.map(detail,todo):
        if r: rows.append(r)

import os
_RAW=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),"data","raw")
os.makedirs(_RAW,exist_ok=True)
with open(os.path.join(_RAW,"jds_cn.jsonl"),"w") as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+"\n")

dates=sorted(d for d in (r["date"] for r in rows) if d)
avg=sum(len(r["body"]) for r in rows)/max(len(rows),1)
print(f"保存 {len(rows)} 份腾讯JD -> data/jds_cn.jsonl")
print(f"日期范围: {dates[0] if dates else '?'} .. {dates[-1] if dates else '?'}")
print(f"平均正文: {avg:.0f} 字")
print("样例:")
for r in rows[:6]: print(f"  {r['title']}  |  {r['location']}  |  {r['date']}  |  {r['years']}")
