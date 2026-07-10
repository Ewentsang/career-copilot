#!/usr/bin/env python3
# 把分析结果导出成前端用的静态 JSON(web/data/*.json),并生成一个"假人"匹配结果用于默认展示。
import json, os, re
from collections import defaultdict, Counter

ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA=os.path.join(ROOT,"data")
WEB=os.path.join(ROOT,"web","data")
os.makedirs(WEB,exist_ok=True)

TAXONOMY=[
 "LLM/大模型","Prompt Engineering","RAG/检索增强","AI Agents/智能体","Model Evaluation/评测",
 "Fine-tuning/微调","Tool Use & Function Calling","MCP","Multimodal/多模态","Machine Learning/机器学习",
 "Model API/API产品","Data Analysis/数据分析","SQL","Python","A/B Testing/实验",
 "Statistics/统计","Coding/编程能力","Cloud/云","Roadmap/产品规划","Product Strategy/产品战略",
 "Metrics & KPI/指标","User Research/用户研究","Stakeholder Mgmt/干系人管理","Cross-functional/跨职能协作",
 "Go-to-Market/GTM","Growth/增长","Enterprise/B2B","AI Safety/Trust/安全可信","Developer/Platform产品",
 "Data Pipeline/数据工程",
]
CN={"字节跳动","腾讯","智谱","阿里","MiniMax","阿里云","通义千问","阿里国际","阿里控股","DeepSeek"}
cn_num={'一':1,'两':2,'二':2,'三':3,'四':4,'五':5}
def min_years(*t):
    for s in t:
        s=str(s or "")
        m=re.search(r'(\d+)\s*[-~到至]\s*\d+\s*年',s) or re.search(r'(\d+)\s*年以上',s) or re.search(r'(\d+)\s*年',s)
        if m: return int(m.group(1))
        m=re.search(r'([一二两三四五])\s*年',s)
        if m: return cn_num.get(m.group(1))
    return None

skills_rows=[json.loads(l) for l in open(os.path.join(DATA,"skills_cache.jsonl")) if l.strip()]
raw={(r["company"],r["title"],r.get("date","")):r for r in (json.loads(l) for l in open(os.path.join(DATA,"all_jds.jsonl")) if l.strip())}
N=len(skills_rows)
cn=[r for r in skills_rows if r["company"] in CN]; ov=[r for r in skills_rows if r["company"] not in CN]

def freq(sub):
    c=Counter()
    for r in sub:
        for s in set(r["skills"]): c[s]+=1
    return c
allc,cnf,ovf=freq(skills_rows),freq(cn),freq(ov)

# 1) 能力全景 + 中外
panorama=[]
for s in TAXONOMY:
    panorama.append(dict(skill=s,
        pct=round(100*allc[s]/max(N,1)),
        cn=round(100*cnf[s]/max(len(cn),1)),
        ov=round(100*ovf[s]/max(len(ov),1))))
panorama.sort(key=lambda x:-x["pct"])
json.dump({"total":N,"cn":len(cn),"ov":len(ov),"skills":panorama},
          open(os.path.join(WEB,"panorama.json"),"w"),ensure_ascii=False)

# 2) 趋势(最近12月首发,按季度)
CUT="2025-07"
recent=[r for r in skills_rows if r.get("date","")>=CUT]
def q(d): return f"{d[:4]}Q{(int(d[5:7])-1)//3+1}" if d and len(d)>=7 else None
b=defaultdict(list)
for r in recent:
    qq=q(r["date"])
    if qq: b[qq].append(r)
qs=[x for x in sorted(b) if len(b[x])>=10]
tr=[]
for s in TAXONOMY:
    vals=[round(100*sum(1 for r in b[x] if s in r["skills"])/len(b[x])) for x in qs]
    if vals: tr.append(dict(skill=s,values=vals,delta=vals[-1]-vals[0]))
json.dump({"quarters":qs,"skills":tr,
           "risers":sorted(tr,key=lambda x:-x["delta"])[:5],
           "fallers":sorted(tr,key=lambda x:x["delta"])[:5]},
          open(os.path.join(WEB,"trend.json"),"w"),ensure_ascii=False)

# 3) 岗位榜(国内 AI方向 1-3年)+ 供后端匹配用的技能
def is_ai(t): return bool(re.search(r'AI|大模型|模型|Agent|AIGC|LLM|智能|生成|多模态|Prompt',t,re.I))
jobs=[]
for key,r in raw.items():
    if r["company"] not in CN: continue
    if re.search(r'实习|校招|校园|intern',r["title"],re.I): continue
    if not is_ai(r["title"]): continue
    c={x["_key"]:x for x in skills_rows}.get(r["company"]+"|"+r["title"]+"|"+r.get("date",""),{})
    my=min_years(r.get("years",""),c.get("years",""),r.get("body","")[:400])
    sen=c.get("seniority","")
    ok=(1<=my<=3) if my is not None else (sen in ("junior","mid") and not re.search(r'资深|高级|专家|总监|senior|staff|lead',r["title"],re.I))
    if not ok: continue
    need=c.get("skills",[])
    if not need: continue
    jobs.append(dict(company=r["company"],title=r["title"],years=my,
        location=r.get("location",""),seniority=sen,skills=need,
        url=r.get("url",""),role_type="ai_pm"))
json.dump(jobs,open(os.path.join(WEB,"jobs.json"),"w"),ensure_ascii=False)

# 4) 假人默认匹配(马里奥同学:2年 C端AIGC AI PM)
DEMO_LEVELS={
 "Prompt Engineering":3,"User Research/用户研究":3,"Multimodal/多模态":3,"Growth/增长":3,
 "LLM/大模型":2,"AI Agents/智能体":2,"Data Analysis/数据分析":2,"Metrics & KPI/指标":2,
 "A/B Testing/实验":2,"Model Evaluation/评测":2,"Product Strategy/产品战略":2,"Cross-functional/跨职能协作":2,
 "RAG/检索增强":1,"Roadmap/产品规划":1,"GTM":1,
}
def match(levels):
    cand={s for s,v in levels.items() if v>=2}
    res=[]
    for j in jobs:
        need=set(j["skills"])
        if not need: continue
        hit=cand&need; miss=need-cand
        res.append(dict(company=j["company"],title=j["title"],years=j["years"],
            location=j["location"],score=round(100*len(hit)/len(need)),
            nhit=len(hit),hit=sorted(hit),miss=sorted(miss)))
    res.sort(key=lambda x:(-x["score"],-x["nhit"]))
    gap=Counter()
    for r in res:
        for m in r["miss"]: gap[m]+=1
    return res, [dict(skill=s,count=n,pct=round(100*n/max(len(res),1))) for s,n in gap.most_common(8)]

matches,gaps=match(DEMO_LEVELS)
demo=dict(
  name="马里奥同学",
  desc="2 年经验 · C 端 AIGC 方向 AI PM(示例数据,非真人)",
  levels=DEMO_LEVELS,
  top_matches=matches[:10],
  gaps=gaps,
)
json.dump(demo,open(os.path.join(WEB,"demo_match.json"),"w"),ensure_ascii=False)

print(f"导出完成 -> {WEB}")
for f in ["panorama","trend","jobs","demo_match"]:
    p=os.path.join(WEB,f+".json"); print(f"  {f}.json  {os.path.getsize(p)} B")
print(f"岗位榜 {len(jobs)} 个 | 趋势季度 {qs} | 假人匹配Top1 {matches[0]['score']}%")
